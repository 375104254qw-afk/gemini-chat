import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const COMFYUI_URL = (process.env.COMFYUI_URL || 'http://127.0.0.1:8188').replace(/\/+$/, '');
const COMFYUI_DIR = process.env.COMFYUI_DIR || 'D:\\ComfyUI';
const COMFYUI_PYTHON = process.env.COMFYUI_PYTHON || path.join(COMFYUI_DIR, 'venv', 'Scripts', 'python.exe');
const BRANCH = process.env.GITHUB_BRANCH || 'main';
const SCRIPTS_DIR = 'comfyui_scripts';
const FEEDBACK_DIR_REL = 'comfyui_feedback';
const FEEDBACK_DIR = path.join(__dirname, FEEDBACK_DIR_REL);
const PREVIEWS_DIR = path.join(FEEDBACK_DIR, 'previews');
const STATE_FILE = path.join(__dirname, '.comfyui_bridge_state.json');
const MAX_PREVIEW_BYTES = 15 * 1024 * 1024; // Avoid pushing huge videos into git
const MODEL_EXTS = new Set(['.safetensors', '.ckpt', '.pt', '.pth', '.bin', '.onnx', '.gguf']);

function getSystemProxy() {
  if (process.env.HTTPS_PROXY || process.env.https_proxy || process.env.HTTP_PROXY || process.env.http_proxy) {
    return null;
  }
  if (process.platform !== 'win32') return null;
  try {
    const out = execFileSync(
      'reg',
      ['query', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings'],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }
    );
    const enabled = /ProxyEnable\s+REG_DWORD\s+0x1/i.test(out);
    const match = out.match(/ProxyServer\s+REG_SZ\s+(\S+)/i);
    if (enabled && match?.[1]) {
      return match[1].includes('://') ? match[1] : `http://${match[1]}`;
    }
  } catch {
    // ignore
  }
  return null;
}

function runGit(args, { allowProxy = false } = {}) {
  const fullArgs = [];
  if (allowProxy) {
    const proxy = getSystemProxy();
    if (proxy) {
      fullArgs.push('-c', `http.proxy=${proxy}`, '-c', `https.proxy=${proxy}`);
    }
  }
  fullArgs.push('-C', __dirname, ...args);
  return execFileSync('git', fullArgs, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
}

async function comfyFetch(urlPath, options = {}, timeoutMs = 15000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    return await fetch(`${COMFYUI_URL}${urlPath}`, { ...options, signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function pingComfyUI() {
  try {
    const res = await comfyFetch('/system_stats', {}, 5000);
    if (!res.ok) {
      console.error(`[ERR] ComfyUI HTTP ${res.status} at ${COMFYUI_URL}`);
      return null;
    }
    const stats = await res.json();
    const sys = stats?.system || {};
    const dev = stats?.devices?.[0] || {};
    const vramGb = dev.vram_total ? (dev.vram_total / (1024 ** 3)).toFixed(1) : '?';
    const ramGb = sys.ram_total ? (sys.ram_total / (1024 ** 3)).toFixed(1) : '?';
    console.log(
      `[OK] Connected to ComfyUI ${sys.comfyui_version || '?'} at ${COMFYUI_URL} | GPU: ${dev.name || 'N/A'} (${vramGb} GB) | RAM: ${ramGb} GB`
    );
    return stats;
  } catch (err) {
    console.error(`[ERR] Cannot connect to ComfyUI at ${COMFYUI_URL}: ${err.message}`);
    return null;
  }
}

function scanModelFiles(dir) {
  const result = {};
  const modelsRoot = path.join(dir, 'models');
  if (!fs.existsSync(modelsRoot)) return result;
  for (const entry of fs.readdirSync(modelsRoot, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const files = [];
    const walk = (d) => {
      for (const e of fs.readdirSync(d, { withFileTypes: true })) {
        const full = path.join(d, e.name);
        if (e.isDirectory()) walk(full);
        else if (MODEL_EXTS.has(path.extname(e.name).toLowerCase())) {
          files.push(path.relative(path.join(modelsRoot, entry.name), full).replace(/\\/g, '/'));
        }
      }
    };
    try {
      walk(path.join(modelsRoot, entry.name));
    } catch {
      // ignore
    }
    if (files.length > 0) result[entry.name] = files.sort();
  }
  return result;
}

function listDirSafe(p, filterFn) {
  if (!fs.existsSync(p)) return [];
  return fs
    .readdirSync(p, { withFileTypes: true })
    .filter(filterFn)
    .map((e) => e.name)
    .sort();
}

async function writeInventory({ enablePush = true } = {}) {
  fs.mkdirSync(FEEDBACK_DIR, { recursive: true });
  const stats = await pingComfyUI();
  const customNodes = listDirSafe(
    path.join(COMFYUI_DIR, 'custom_nodes'),
    (e) => e.isDirectory() && e.name !== '__pycache__'
  );
  const workflows = listDirSafe(
    path.join(COMFYUI_DIR, 'workflows'),
    (e) => e.isFile() && e.name.toLowerCase().endsWith('.json')
  );
  const models = scanModelFiles(COMFYUI_DIR);

  const inv = {
    updated_at: new Date().toISOString(),
    comfyui_url: COMFYUI_URL,
    comfyui_dir: COMFYUI_DIR,
    online: Boolean(stats),
    system: stats?.system || null,
    devices: stats?.devices || [],
    custom_nodes: customNodes,
    workflows,
    models,
  };

  fs.writeFileSync(path.join(FEEDBACK_DIR, 'env_info.json'), JSON.stringify(inv, null, 2), 'utf8');

  const dev = inv.devices[0] || {};
  const lines = [
    `# ComfyUI 本机环境清单（供 Gemini 网页端参考）`,
    ``,
    `- **更新时间**：${inv.updated_at}`,
    `- **服务地址**：\`${COMFYUI_URL}\`（当前状态：${inv.online ? '**ONLINE**' : 'OFFLINE'}）`,
    `- **安装目录**：\`${COMFYUI_DIR}\``,
    `- **ComfyUI 版本**：${inv.system?.comfyui_version || 'unknown'} | PyTorch: ${inv.system?.pytorch_version || 'unknown'} | Python: ${inv.system?.python_version?.split(' ')[0] || 'unknown'}`,
    `- **GPU**：${dev.name || 'N/A'} | VRAM: ${dev.vram_total ? (dev.vram_total / 1024 ** 3).toFixed(1) + ' GB' : 'N/A'}`,
    `- **RAM**：${inv.system?.ram_total ? (inv.system.ram_total / 1024 ** 3).toFixed(1) + ' GB' : 'N/A'}`,
    ``,
    `## 现有 API 工作流（\`${COMFYUI_DIR}\\workflows\`）`,
    ...workflows.map((w) => `- \`${w}\``),
    ``,
    `## 已安装 Custom Nodes（${customNodes.length} 个）`,
    ...customNodes.map((n) => `- \`${n}\``),
    ``,
    `## 已安装模型`,
  ];
  for (const [cat, list] of Object.entries(models)) {
    lines.push(`### ${cat} (${list.length})`);
    for (const f of list) lines.push(`- \`${f}\``);
  }
  lines.push('');
  fs.writeFileSync(path.join(FEEDBACK_DIR, 'env_info.md'), lines.join('\n'), 'utf8');
  console.log(`[OK] Wrote ${FEEDBACK_DIR_REL}/env_info.md and env_info.json`);

  if (enablePush) {
    pushFeedbackDir('chore(comfyui): update local env inventory');
  }
}

function preparePreviewDir() {
  fs.mkdirSync(PREVIEWS_DIR, { recursive: true });
  for (const name of fs.readdirSync(PREVIEWS_DIR)) {
    if (/\.(png|jpe?g|webp)$/i.test(name)) {
      try {
        fs.unlinkSync(path.join(PREVIEWS_DIR, name));
      } catch {
        // ignore
      }
    }
  }
}

function listPreviewFiles() {
  if (!fs.existsSync(PREVIEWS_DIR)) return [];
  return fs
    .readdirSync(PREVIEWS_DIR)
    .filter((f) => /\.(png|jpe?g|webp)$/i.test(f))
    .sort()
    .map((f) => `${FEEDBACK_DIR_REL}/previews/${f}`);
}

function pushFeedbackDir(commitMsg) {
  try {
    runGit(['add', FEEDBACK_DIR_REL]);
    const status = runGit(['status', '--porcelain', '--', FEEDBACK_DIR_REL]);
    if (!status) {
      console.log(`[FEEDBACK] No changes in ${FEEDBACK_DIR_REL}/ to push.`);
      return null;
    }
    runGit(['commit', '-m', commitMsg, '--', FEEDBACK_DIR_REL]);
    runGit(['push', 'origin', BRANCH], { allowProxy: true });
    const newHead = runGit(['rev-parse', 'HEAD']);
    console.log(`[FEEDBACK] Pushed ${FEEDBACK_DIR_REL}/ to origin/${BRANCH} (${newHead.slice(0, 7)}).`);
    return newHead;
  } catch (err) {
    console.warn(`[FEEDBACK] Could not push ${FEEDBACK_DIR_REL}/ to GitHub:`, err.message);
    return null;
  }
}

function writeAndPushFeedback({ targetPath, commitSha, ok, stdout, errorMsg, outputs = [], promptId = '', enablePush }) {
  fs.mkdirSync(FEEDBACK_DIR, { recursive: true });
  const nowIso = new Date().toISOString();
  const previews = listPreviewFiles();
  const shortSha = (commitSha || 'local').slice(0, 7);

  const report = {
    timestamp: nowIso,
    target: targetPath,
    source_commit: commitSha || 'local',
    prompt_id: promptId || null,
    status: ok ? 'success' : 'error',
    outputs,
    previews,
    stdout: (stdout || '').trim(),
    error: errorMsg || '',
  };
  fs.writeFileSync(path.join(FEEDBACK_DIR, 'last_run.json'), JSON.stringify(report, null, 2), 'utf8');

  const md = [
    `# ComfyUI Bridge Execution Feedback`,
    ``,
    `- **Time**: ${nowIso}`,
    `- **Target**: \`${targetPath}\``,
    `- **Source Commit**: \`${commitSha || 'local'}\``,
    promptId ? `- **Prompt ID**: \`${promptId}\`` : null,
    `- **Status**: ${ok ? 'SUCCESS' : 'ERROR'}`,
    `- **Previews**: ${previews.length ? previews.map((p) => `\`${p}\``).join(', ') : '(none)'}`,
    outputs.length ? `- **All Outputs**: ${outputs.map((o) => `\`${o}\``).join(', ')}` : null,
    ``,
    `## Output`,
    '```text',
    (stdout || '(empty)').trim(),
    '```',
  ].filter((x) => x !== null);
  if (errorMsg) {
    md.push('', '## Error', '```text', String(errorMsg).trim(), '```');
  }
  fs.writeFileSync(path.join(FEEDBACK_DIR, 'last_run.md'), md.join('\n') + '\n', 'utf8');

  if (!enablePush) return null;
  return pushFeedbackDir(`chore(comfyui-feedback): ${ok ? 'ok' : 'err'} ${targetPath} @ ${shortSha}`);
}

async function runWorkflowJson(jsonText, label) {
  let workflow;
  try {
    workflow = JSON.parse(jsonText);
  } catch (err) {
    return { ok: false, stdout: '', errorMsg: `Invalid JSON in ${label}: ${err.message}`, outputs: [], promptId: '' };
  }
  if (workflow.prompt && typeof workflow.prompt === 'object') {
    workflow = workflow.prompt; // Allow wrapped {"prompt": {...}} payloads
  }

  preparePreviewDir();
  console.log(`[RUN] Submitting workflow ${label} to ${COMFYUI_URL}/prompt ...`);
  const submitRes = await comfyFetch('/prompt', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt: workflow, client_id: `gemini-github-bridge-${Date.now()}` }),
  }, 30000);

  const submitBody = await submitRes.text();
  if (!submitRes.ok) {
    return { ok: false, stdout: '', errorMsg: `HTTP ${submitRes.status}: ${submitBody}`, outputs: [], promptId: '' };
  }
  const submitJson = JSON.parse(submitBody);
  const promptId = submitJson.prompt_id;
  if (!promptId) {
    return { ok: false, stdout: '', errorMsg: `Missing prompt_id: ${submitBody}`, outputs: [], promptId: '' };
  }
  console.log(`[WAIT] Prompt queued: ${promptId}. Polling /history/${promptId} ...`);

  const maxWaitMs = Number(process.env.COMFYUI_TIMEOUT_MS || 20 * 60 * 1000);
  const startedAt = Date.now();
  let entry = null;

  while (Date.now() - startedAt < maxWaitMs) {
    await new Promise((r) => setTimeout(r, 2000));
    const hRes = await comfyFetch(`/history/${encodeURIComponent(promptId)}`, {}, 15000);
    if (!hRes.ok) continue;
    const hJson = await hRes.json();
    if (hJson && hJson[promptId]) {
      entry = hJson[promptId];
      break;
    }
  }

  if (!entry) {
    return { ok: false, stdout: '', errorMsg: `Timed out waiting for prompt ${promptId}`, outputs: [], promptId };
  }

  const statusObj = entry.status || {};
  if (statusObj.status_str === 'error') {
    return {
      ok: false,
      stdout: '',
      errorMsg: JSON.stringify(statusObj.messages || statusObj, null, 2),
      outputs: [],
      promptId,
    };
  }

  const collected = [];
  const savedPreviews = [];
  const outputsObj = entry.outputs || {};
  for (const [nodeId, nodeOut] of Object.entries(outputsObj)) {
    for (const kind of ['images', 'gifs', 'videos']) {
      const items = nodeOut?.[kind];
      if (!Array.isArray(items)) continue;
      for (const item of items) {
        const fname = item.filename;
        const sub = item.subfolder || '';
        const type = item.type || 'output';
        if (!fname) continue;
        const relOut = path.join(sub, fname).replace(/\\/g, '/');
        collected.push(`[node ${nodeId}/${kind}] ${relOut} (${type})`);

        if (/\.(png|jpe?g|webp)$/i.test(fname)) {
          try {
            const qs = new URLSearchParams({ filename: fname, subfolder: sub, type });
            const imgRes = await comfyFetch(`/view?${qs.toString()}`, {}, 30000);
            if (imgRes.ok) {
              const buf = Buffer.from(await imgRes.arrayBuffer());
              if (buf.length <= MAX_PREVIEW_BYTES) {
                const safeName = `n${nodeId}_${path.basename(fname)}`;
                fs.writeFileSync(path.join(PREVIEWS_DIR, safeName), buf);
                savedPreviews.push(safeName);
              }
            }
          } catch (err) {
            console.warn(`[WARN] Could not download preview ${fname}:`, err.message);
          }
        }
      }
    }
  }

  const elapsed = ((Date.now() - startedAt) / 1000).toFixed(1);
  const summary = [
    `Prompt ${promptId} completed in ${elapsed}s`,
    `Outputs (${collected.length}):`,
    ...collected.map((c) => `  - ${c}`),
    `Saved previews (${savedPreviews.length}): ${savedPreviews.join(', ') || '(none)'}`,
  ].join('\n');
  console.log(`[OK] ${label}\n${summary}`);
  return { ok: true, stdout: summary, errorMsg: '', outputs: collected, promptId };
}

function runPythonScript(code, label) {
  preparePreviewDir();
  const tmpFile = path.join(__dirname, '.tmp_comfyui_script.py');
  fs.writeFileSync(tmpFile, code, 'utf8');
  const pythonBin = fs.existsSync(COMFYUI_PYTHON) ? COMFYUI_PYTHON : 'python';
  console.log(`[RUN] Executing ${label} via ${pythonBin} ...`);
  try {
    const out = execFileSync(pythonBin, [tmpFile], {
      cwd: COMFYUI_DIR,
      encoding: 'utf8',
      timeout: 20 * 60 * 1000,
      env: {
        ...process.env,
        COMFYUI_URL,
        COMFYUI_DIR,
        COMFYUI_FEEDBACK_DIR: FEEDBACK_DIR,
        COMFYUI_REPO_DIR: __dirname,
      },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    console.log(`[OK] ${label} finished.`);
    if (out.trim()) console.log(out.trim());
    return { ok: true, stdout: out, errorMsg: '', outputs: [], promptId: '' };
  } catch (err) {
    const errMsg = [err.stderr, err.stdout, err.message].filter(Boolean).join('\n').trim();
    console.error(`[ERR] ${label} failed:\n${errMsg}`);
    return { ok: false, stdout: err.stdout || '', errorMsg: errMsg, outputs: [], promptId: '' };
  } finally {
    try {
      fs.unlinkSync(tmpFile);
    } catch {
      // ignore
    }
  }
}

function isSafeScriptPath(relPath) {
  const n = relPath.replace(/\\/g, '/').replace(/^\.\//, '');
  if (!n.startsWith(`${SCRIPTS_DIR}/`)) return false;
  if (!n.endsWith('.json') && !n.endsWith('.py')) return false;
  if (n.includes('..')) return false;
  return true;
}

function loadState() {
  try {
    return JSON.parse(fs.readFileSync(STATE_FILE, 'utf8'));
  } catch {
    return { lastCommit: '' };
  }
}

function saveState(s) {
  fs.writeFileSync(STATE_FILE, JSON.stringify(s, null, 2), 'utf8');
}

function pullLatestFromOrigin() {
  runGit(['fetch', 'origin', BRANCH], { allowProxy: true });
  return runGit(['rev-parse', `origin/${BRANCH}`]);
}

function getChangedTargets(fromCommit, toCommit) {
  if (!fromCommit || fromCommit === toCommit) return [];
  try {
    const out = runGit(['diff', '--name-only', '--diff-filter=AM', fromCommit, toCommit, '--', SCRIPTS_DIR]);
    return out
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(isSafeScriptPath);
  } catch {
    return [];
  }
}

function syncLocalFastForward() {
  try {
    runGit(['merge', '--ff-only', `origin/${BRANCH}`]);
  } catch {
    console.warn(`[WARN] Could not fast-forward local ${BRANCH}; reading directly from origin/${BRANCH}.`);
  }
}

function parseArgs(argv) {
  const opts = { cmd: 'run', file: null, autoRun: false, noPull: false, pushFeedback: true, interval: 5 };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--auto-run') opts.autoRun = true;
    else if (a === '--no-pull') opts.noPull = true;
    else if (a === '--no-feedback') opts.pushFeedback = false;
    else if (a === '--interval') {
      const n = Number(argv[++i]);
      if (Number.isFinite(n) && n >= 2) opts.interval = n;
    } else {
      positional.push(a);
    }
  }
  if (positional[0]) opts.cmd = positional[0];
  if (positional[1]) opts.file = positional[1];
  return opts;
}

async function executeTarget(content, relPath, label) {
  if (relPath.toLowerCase().endsWith('.json')) {
    return await runWorkflowJson(content, label);
  }
  return runPythonScript(content, label);
}

async function cmdRun(opts) {
  const targetRel = (opts.file || `${SCRIPTS_DIR}/latest.json`).replace(/\\/g, '/');
  if (opts.noPull) {
    const abs = path.resolve(__dirname, targetRel);
    const content = fs.readFileSync(abs, 'utf8');
    const res = await executeTarget(content, targetRel, targetRel);
    writeAndPushFeedback({ targetPath: targetRel, commitSha: 'local', ...res, enablePush: opts.pushFeedback });
    return;
  }

  const remoteCommit = pullLatestFromOrigin();
  syncLocalFastForward();
  if (!isSafeScriptPath(targetRel)) {
    throw new Error(`Refusing path outside ${SCRIPTS_DIR}/*.{json,py}: ${targetRel}`);
  }
  const content = runGit(['show', `${remoteCommit}:${targetRel}`]);
  const res = await executeTarget(content, targetRel, `${targetRel} @ ${remoteCommit.slice(0, 7)}`);
  const pushedHead = writeAndPushFeedback({ targetPath: targetRel, commitSha: remoteCommit, ...res, enablePush: opts.pushFeedback });
  saveState({ lastCommit: pushedHead || remoteCommit });
}

async function cmdWatch(opts) {
  console.log(`========================================================`);
  console.log(` Gemini <-> GitHub <-> ComfyUI Bridge (2-Way Feedback)`);
  console.log(` Repo branch : origin/${BRANCH}`);
  console.log(` Watch dir   : ${SCRIPTS_DIR}/*.{json,py}`);
  console.log(` Feedback    : ${opts.pushFeedback ? `${FEEDBACK_DIR_REL}/ -> push origin/${BRANCH}` : 'OFF'}`);
  console.log(` ComfyUI URL : ${COMFYUI_URL}`);
  console.log(` Interval    : ${opts.interval}s`);
  console.log(` Auto-run    : ${opts.autoRun ? 'ON (executes new commits pushed to main)' : 'OFF (notify only; pass --auto-run to execute)'}`);
  console.log(`========================================================`);

  await pingComfyUI();

  let state = loadState();
  if (!state.lastCommit) {
    try {
      state.lastCommit = pullLatestFromOrigin();
      saveState(state);
      console.log(`[INIT] Tracking from commit ${state.lastCommit.slice(0, 7)}. Waiting for new workflows/scripts...`);
    } catch (err) {
      console.warn('[WARN] Initial git fetch failed:', err.message);
    }
  } else {
    console.log(`[INIT] Resuming from commit ${state.lastCommit.slice(0, 7)}. Waiting for new workflows/scripts...`);
  }

  while (true) {
    await new Promise((r) => setTimeout(r, opts.interval * 1000));
    try {
      const remoteCommit = pullLatestFromOrigin();
      if (remoteCommit === state.lastCommit) continue;

      const changed = getChangedTargets(state.lastCommit, remoteCommit);
      const prev = state.lastCommit;
      state.lastCommit = remoteCommit;
      saveState(state);

      if (changed.length === 0) {
        console.log(`[INFO] New commit ${remoteCommit.slice(0, 7)} (from ${prev.slice(0, 7)}), no ${SCRIPTS_DIR}/ changes.`);
        continue;
      }

      console.log(`\n[NEW] Commit ${remoteCommit.slice(0, 7)} updated: ${changed.join(', ')}`);
      syncLocalFastForward();

      if (opts.autoRun) {
        for (const relPath of changed) {
          try {
            const content = runGit(['show', `${remoteCommit}:${relPath}`]);
            const res = await executeTarget(content, relPath, `${relPath} @ ${remoteCommit.slice(0, 7)}`);
            const pushedHead = writeAndPushFeedback({ targetPath: relPath, commitSha: remoteCommit, ...res, enablePush: opts.pushFeedback });
            if (pushedHead) {
              state.lastCommit = pushedHead;
              saveState(state);
            }
          } catch (err) {
            console.error(`[ERR] Failed to execute ${relPath}:`, err.message);
          }
        }
      } else {
        for (const relPath of changed) {
          console.log(`[HINT] To run manually: node comfyui_bridge.mjs run ${relPath}`);
        }
      }
    } catch (err) {
      console.warn('[WARN] Poll failed:', err.message);
    }
  }
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.cmd === 'ping') {
    const ok = Boolean(await pingComfyUI());
    process.exit(ok ? 0 : 1);
  } else if (opts.cmd === 'inventory') {
    await writeInventory({ enablePush: opts.pushFeedback });
  } else if (opts.cmd === 'run') {
    await cmdRun(opts);
  } else if (opts.cmd === 'watch') {
    await cmdWatch(opts);
  } else {
    console.log(`Usage:
  node comfyui_bridge.mjs ping
  node comfyui_bridge.mjs inventory [--no-feedback]
  node comfyui_bridge.mjs run [comfyui_scripts/latest.json|latest.py] [--no-pull] [--no-feedback]
  node comfyui_bridge.mjs watch [--auto-run] [--no-feedback] [--interval 5]`);
    process.exit(1);
  }
}

main().catch((err) => {
  console.error('[FATAL]', err.message);
  process.exit(1);
});
