import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT || 3456);
const HOST = '127.0.0.1';

const AVAILABLE_MODELS = [
  { id: 'gemini-3-flash-preview', label: 'Gemini 3 Flash（快速）' },
  { id: 'gemini-3-pro-preview', label: 'Gemini 3 Pro（深度决策）' },
];

function loadApiKey() {
  if (process.env.GEMINI_API_KEY && process.env.GEMINI_API_KEY.trim()) {
    return process.env.GEMINI_API_KEY.trim();
  }
  const configPath = path.join(os.homedir(), '.gemini', 'config', 'mcp_config.json');
  try {
    const raw = fs.readFileSync(configPath, 'utf8');
    const cfg = JSON.parse(raw);
    const key = cfg?.mcpServers?.gemini?.env?.GEMINI_API_KEY;
    if (key && key !== 'YOUR_GEMINI_API_KEY') {
      return String(key).trim();
    }
  } catch {
    // ignore
  }
  return '';
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', (chunk) => {
      data += chunk;
      if (data.length > 5 * 1024 * 1024) {
        req.destroy();
        reject(new Error('Request body too large'));
      }
    });
    req.on('end', () => {
      try {
        resolve(data ? JSON.parse(data) : {});
      } catch (e) {
        reject(e);
      }
    });
    req.on('error', reject);
  });
}

function sendJson(res, status, obj) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(obj));
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);

  if (req.method === 'GET' && url.pathname === '/api/status') {
    const apiKey = loadApiKey();
    return sendJson(res, 200, {
      ok: Boolean(apiKey),
      hasKey: Boolean(apiKey),
      models: AVAILABLE_MODELS,
    });
  }

  if (req.method === 'POST' && url.pathname === '/api/chat') {
    const apiKey = loadApiKey();
    if (!apiKey) {
      return sendJson(res, 400, { error: '未检测到 GEMINI_API_KEY，请在 ~/.gemini/config/mcp_config.json 中配置。' });
    }

    let body;
    try {
      body = await readJsonBody(req);
    } catch {
      return sendJson(res, 400, { error: '无效的请求 JSON' });
    }

    const allowedIds = new Set(AVAILABLE_MODELS.map((m) => m.id));
    const model = allowedIds.has(body.model) ? body.model : AVAILABLE_MODELS[0].id;
    const messages = Array.isArray(body.messages) ? body.messages : [];
    const systemPrompt = typeof body.systemPrompt === 'string' ? body.systemPrompt.trim() : '';
    const thinkingLevel = ['low', 'medium', 'high'].includes(body.thinkingLevel) ? body.thinkingLevel : '';

    if (messages.length === 0) {
      return sendJson(res, 400, { error: '消息不能为空' });
    }

    const contents = messages
      .filter((m) => m && (m.role === 'user' || m.role === 'model') && typeof m.text === 'string' && m.text.trim())
      .map((m) => ({
        role: m.role,
        parts: [{ text: m.text }],
      }));

    const payload = { contents };
    if (systemPrompt) {
      payload.systemInstruction = { parts: [{ text: systemPrompt }] };
    }
    if (thinkingLevel) {
      const normalizedLevel = model.includes('pro') && thinkingLevel === 'medium' ? 'high' : thinkingLevel;
      payload.generationConfig = {
        thinkingConfig: { thinkingLevel: normalizedLevel },
      };
    }

    const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:streamGenerateContent?alt=sse&key=${encodeURIComponent(apiKey)}`;

    let upstream;
    try {
      upstream = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    } catch (err) {
      return sendJson(res, 502, { error: `连接 Gemini API 失败：${err?.message || String(err)}` });
    }

    if (!upstream.ok || !upstream.body) {
      const errText = await upstream.text().catch(() => '');
      return sendJson(res, upstream.status || 502, {
        error: errText || `Gemini API 返回错误（HTTP ${upstream.status}）`,
      });
    }

    res.writeHead(200, {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform',
      Connection: 'keep-alive',
    });

    const reader = upstream.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    req.on('close', () => {
      reader.cancel().catch(() => {});
    });

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const lines = buffer.split(/\r?\n/);
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data:')) continue;
          const dataStr = line.slice(5).trim();
          if (!dataStr || dataStr === '[DONE]') continue;
          try {
            const parsed = JSON.parse(dataStr);
            const parts = parsed?.candidates?.[0]?.content?.parts || [];
            for (const part of parts) {
              if (part.thought && typeof part.text === 'string') {
                res.write(`data: ${JSON.stringify({ type: 'thought', text: part.text })}\n\n`);
              } else if (typeof part.text === 'string') {
                res.write(`data: ${JSON.stringify({ type: 'text', text: part.text })}\n\n`);
              }
            }
          } catch {
            // skip malformed chunk
          }
        }
      }
      res.write(`data: ${JSON.stringify({ type: 'done' })}\n\n`);
    } catch (err) {
      res.write(`data: ${JSON.stringify({ type: 'error', error: err?.message || String(err) })}\n\n`);
    } finally {
      res.end();
    }
    return;
  }

  if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/index.html')) {
    const filePath = path.join(__dirname, 'public', 'index.html');
    try {
      const html = fs.readFileSync(filePath, 'utf8');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
    } catch {
      res.writeHead(404);
      res.end('index.html not found');
    }
    return;
  }

  res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
  res.end('Not found');
});

server.listen(PORT, HOST, () => {
  console.log(`Gemini Chat running at http://${HOST}:${PORT}`);
  console.log(`API Key loaded: ${Boolean(loadApiKey())}`);
});
