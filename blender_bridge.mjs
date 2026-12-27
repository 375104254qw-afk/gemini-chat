import net from 'node:net';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HOST = process.env.BLENDER_MCP_HOST || '127.0.0.1';
const PORT = Number(process.env.BLENDER_MCP_PORT || 9876);
const BRANCH = process.env.GITHUB_BRANCH || 'main';
const SCRIPTS_DIR = 'blender_scripts';
const FEEDBACK_DIR_REL = 'blender_feedback';
const FEEDBACK_DIR = path.join(__dirname, FEEDBACK_DIR_REL);
const PREVIEWS_DIR = path.join(FEEDBACK_DIR, 'previews');
const STATE_FILE = path.join(__dirname, '.blender_bridge_state.json');

function getSystemProxy() {
  if (process.env.HTTPS_PROXY || process.env.https_proxy || process.env.HTTP_PROXY || process.env.http_proxy) {
    return null; // git respects env vars automatically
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
      const server = match[1].includes('://') ? match[1] : `http://${match[1]}`;
      return server;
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

function sendBlenderCommand(payload, timeoutMs = 120000) {
  return new Promise((resolve, reject) => {
    const socket = new net.Socket();
    let buffer = '';
    let settled = false;

    const finish = (err, data) => {
      if (settled) return;
      settled = true;
      socket.destroy();
      if (err) reject(err);
      else resolve(data);
    };

    socket.setTimeout(timeoutMs, () => {
      finish(new Error(`Timed out waiting for Blender MCP at ${HOST}:${PORT}`));
    });

    socket.on('error', (err) => {
      finish(new Error(`Cannot connect to Blender MCP at ${HOST}:${PORT}: ${err.message}`));
    });

    socket.on('data', (chunk) => {
      buffer += chunk.toString('utf8');
      try {
        const parsed = JSON.parse(buffer);
        finish(null, parsed);
      } catch {
        // Incomplete JSON chunk; wait for more data
      }
    });

    socket.connect(PORT, HOST, () => {
      socket.write(JSON.stringify(payload), 'utf8');
    });
  });
}

async function pingBlender() {
  const res = await sendBlenderCommand({ type: 'ping' }, 5000);
  if (res?.status === 'success') {
    console.log(`[OK] Connected to Blender MCP at ${HOST}:${PORT}`);
    return true;
  }
  console.error('[ERR] Unexpected response from Blender MCP:', res);
  return false;
}

function prepareFeedbackDirs() {
  fs.mkdirSync(PREVIEWS_DIR, { recursive: true });
  for (const name of fs.readdirSync(PREVIEWS_DIR)) {
    if (name.toLowerCase().endsWith('.png') || name.toLowerCase().endsWith('.jpg')) {
      try {
        fs.unlinkSync(path.join(PREVIEWS_DIR, name));
      } catch {
        // ignore
      }
    }
  }
}

function injectFeedbackEnv(code) {
  const escapedFeedback = FEEDBACK_DIR.replace(/\\/g, '\\\\');
  const escapedRepo = __dirname.replace(/\\/g, '\\\\');
  const header =
    `# [blender_bridge injected]\n` +
    `BLENDER_FEEDBACK_DIR = r"${escapedFeedback}"\n` +
    `BLENDER_REPO_DIR = r"${escapedRepo}"\n`;
  return header + code;
}

function listPreviewFiles() {
  if (!fs.existsSync(PREVIEWS_DIR)) return [];
  return fs
    .readdirSync(PREVIEWS_DIR)
    .filter((f) => /\.(png|jpe?g)$/i.test(f))
    .sort()
    .map((f) => `${FEEDBACK_DIR_REL}/previews/${f}`);
}

function writeAndPushFeedback({ scriptPath, commitSha, ok, stdout, errorMsg, enablePush }) {
  fs.mkdirSync(FEEDBACK_DIR, { recursive: true });
  const nowIso = new Date().toISOString();
  const previews = listPreviewFiles();
  const shortSha = (commitSha || 'local').slice(0, 7);

  const reportObj = {
    timestamp: nowIso,
    script: scriptPath,
    source_commit: commitSha || 'local',
    status: ok ? 'success' : 'error',
    stdout: (stdout || '').trim(),
    error: errorMsg || '',
    previews,
  };

  fs.writeFileSync(
    path.join(FEEDBACK_DIR, 'last_run.json'),
    JSON.stringify(reportObj, null, 2),
    'utf8'
  );

  const mdLines = [
    `# Blender Bridge Execution Feedback`,
    ``,
    `- **Time**: ${nowIso}`,
    `- **Script**: \`${scriptPath}\``,
    `- **Source Commit**: \`${commitSha || 'local'}\``,
    `- **Status**: ${ok ? 'SUCCESS' : 'ERROR'}`,
    `- **Previews**: ${previews.length > 0 ? previews.map((p) => `\`${p}\``).join(', ') : '(none)'}`,
    ``,
    `## Blender Output`,
    '```text',
    (stdout || '(empty)').trim(),
    '```',
  ];
  if (errorMsg) {
    mdLines.push('', '## Error', '```text', String(errorMsg).trim(), '```');
  }
  fs.writeFileSync(path.join(FEEDBACK_DIR, 'last_run.md'), mdLines.join('\n') + '\n', 'utf8');

  if (!enablePush) return null;

  try {
    runGit(['add', FEEDBACK_DIR_REL]);
    const status = runGit(['status', '--porcelain', '--', FEEDBACK_DIR_REL]);
    if (!status) {
      console.log('[FEEDBACK] No changes in blender_feedback/ to push.');
      return null;
    }
    const msg = `chore(feedback): ${ok ? 'ok' : 'err'} ${scriptPath} @ ${shortSha}`;
    runGit(['commit', '-m', msg, '--', FEEDBACK_DIR_REL]);
    runGit(['push', 'origin', BRANCH], { allowProxy: true });
    const newHead = runGit(['rev-parse', 'HEAD']);
    console.log(`[FEEDBACK] Pushed report & ${previews.length} preview(s) to origin/${BRANCH} (${newHead.slice(0, 7)}).`);
    return newHead;
  } catch (err) {
    console.warn('[FEEDBACK] Could not push feedback to GitHub:', err.message);
    return null;
  }
}

async function executeCodeInBlender(code, label = 'script') {
  console.log(`[RUN] Executing ${label} in Blender (${code.length} chars)...`);
  prepareFeedbackDirs();
  const wrapped = injectFeedbackEnv(code);
  try {
    const res = await sendBlenderCommand({ type: 'execute_code', params: { code: wrapped } }, 180000);
    if (res?.status === 'success') {
      const out = res?.result?.result || '';
      console.log(`[OK] ${label} finished.`);
      if (out.trim()) {
        console.log('--- Blender stdout ---');
        console.log(out.trim());
        console.log('----------------------');
      }
      return { ok: true, stdout: out, errorMsg: '' };
    }
    const errText = res?.message || JSON.stringify(res);
    console.error(`[ERR] ${label} failed:`, errText);
    return { ok: false, stdout: '', errorMsg: errText };
  } catch (err) {
    console.error(`[ERR] ${label} failed:`, err.message);
    return { ok: false, stdout: '', errorMsg: err.message };
  }
}

function isSafeScriptPath(relPath) {
  const normalized = relPath.replace(/\\/g, '/').replace(/^\.\//, '');
  if (!normalized.startsWith(`${SCRIPTS_DIR}/`)) return false;
  if (!normalized.endsWith('.py')) return false;
  if (normalized.includes('..')) return false;
  return true;
}

function loadState() {
  try {
    return JSON.parse(fs.readFileSync(STATE_FILE, 'utf8'));
  } catch {
    return { lastCommit: '' };
  }
}

function saveState(state) {
  fs.writeFileSync(STATE_FILE, JSON.stringify(state, null, 2), 'utf8');
}

function pullLatestFromOrigin() {
  runGit(['fetch', 'origin', BRANCH], { allowProxy: true });
  const remoteCommit = runGit(['rev-parse', `origin/${BRANCH}`]);
  return remoteCommit;
}

function getChangedScripts(fromCommit, toCommit) {
  if (!fromCommit || fromCommit === toCommit) {
    return [];
  }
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

function readScriptFromRemoteCommit(commitRef, relPath) {
  if (!isSafeScriptPath(relPath)) {
    throw new Error(`Refusing unsafe script path: ${relPath}`);
  }
  return runGit(['show', `${commitRef}:${relPath}`]);
}

function syncLocalFastForward() {
  try {
    runGit(['merge', '--ff-only', `origin/${BRANCH}`]);
  } catch {
    console.warn(`[WARN] Could not fast-forward local ${BRANCH} (local changes may exist). Reading directly from origin/${BRANCH}.`);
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

async function cmdRun(opts) {
  let targetRel = opts.file ? opts.file.replace(/\\/g, '/') : `${SCRIPTS_DIR}/latest.py`;

  if (opts.noPull || (opts.file && fs.existsSync(path.resolve(__dirname, targetRel)))) {
    const absPath = path.resolve(__dirname, targetRel);
    const code = fs.readFileSync(absPath, 'utf8');
    const res = await executeCodeInBlender(code, targetRel);
    writeAndPushFeedback({
      scriptPath: targetRel,
      commitSha: 'local',
      ok: res.ok,
      stdout: res.stdout,
      errorMsg: res.errorMsg,
      enablePush: opts.pushFeedback,
    });
    return;
  }

  const remoteCommit = pullLatestFromOrigin();
  syncLocalFastForward();
  if (!isSafeScriptPath(targetRel)) {
    throw new Error(`Refusing path outside ${SCRIPTS_DIR}/*.py: ${targetRel}`);
  }
  const code = readScriptFromRemoteCommit(remoteCommit, targetRel);
  const res = await executeCodeInBlender(code, `${targetRel} @ ${remoteCommit.slice(0, 7)}`);
  const pushedHead = writeAndPushFeedback({
    scriptPath: targetRel,
    commitSha: remoteCommit,
    ok: res.ok,
    stdout: res.stdout,
    errorMsg: res.errorMsg,
    enablePush: opts.pushFeedback,
  });
  saveState({ lastCommit: pushedHead || remoteCommit });
}

async function cmdWatch(opts) {
  console.log(`========================================================`);
  console.log(` Gemini <-> GitHub <-> Blender Bridge (2-Way Feedback)`);
  console.log(` Repo branch : origin/${BRANCH}`);
  console.log(` Watch dir   : ${SCRIPTS_DIR}/*.py`);
  console.log(` Feedback    : ${opts.pushFeedback ? `${FEEDBACK_DIR_REL}/ -> push origin/${BRANCH}` : 'OFF'}`);
  console.log(` Blender MCP : ${HOST}:${PORT}`);
  console.log(` Interval    : ${opts.interval}s`);
  console.log(` Auto-run    : ${opts.autoRun ? 'ON (executes new commits pushed to main)' : 'OFF (notify only; pass --auto-run to auto-execute)'}`);
  console.log(`========================================================`);

  await pingBlender().catch((e) => console.warn('[WARN]', e.message));

  let state = loadState();
  if (!state.lastCommit) {
    try {
      const current = pullLatestFromOrigin();
      state.lastCommit = current;
      saveState(state);
      console.log(`[INIT] Tracking from commit ${current.slice(0, 7)}. Waiting for new scripts...`);
    } catch (err) {
      console.warn('[WARN] Initial git fetch failed:', err.message);
    }
  } else {
    console.log(`[INIT] Resuming from commit ${state.lastCommit.slice(0, 7)}. Waiting for new scripts...`);
  }

  while (true) {
    await new Promise((r) => setTimeout(r, opts.interval * 1000));
    try {
      const remoteCommit = pullLatestFromOrigin();
      if (remoteCommit === state.lastCommit) continue;

      const changed = getChangedScripts(state.lastCommit, remoteCommit);
      const prev = state.lastCommit;
      state.lastCommit = remoteCommit;
      saveState(state);

      if (changed.length === 0) {
        console.log(`[INFO] New commit ${remoteCommit.slice(0, 7)} (from ${prev.slice(0, 7)}), no ${SCRIPTS_DIR}/*.py changes.`);
        continue;
      }

      console.log(`\n[NEW] Commit ${remoteCommit.slice(0, 7)} updated: ${changed.join(', ')}`);
      syncLocalFastForward();

      if (opts.autoRun) {
        for (const relPath of changed) {
          try {
            const code = readScriptFromRemoteCommit(remoteCommit, relPath);
            const res = await executeCodeInBlender(code, `${relPath} @ ${remoteCommit.slice(0, 7)}`);
            const pushedHead = writeAndPushFeedback({
              scriptPath: relPath,
              commitSha: remoteCommit,
              ok: res.ok,
              stdout: res.stdout,
              errorMsg: res.errorMsg,
              enablePush: opts.pushFeedback,
            });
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
          console.log(`[HINT] To run manually: node blender_bridge.mjs run ${relPath}`);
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
    const ok = await pingBlender();
    process.exit(ok ? 0 : 1);
  } else if (opts.cmd === 'run') {
    await cmdRun(opts);
  } else if (opts.cmd === 'watch') {
    await cmdWatch(opts);
  } else {
    console.log(`Usage:
  node blender_bridge.mjs ping
  node blender_bridge.mjs run [blender_scripts/latest.py] [--no-pull] [--no-feedback]
  node blender_bridge.mjs watch [--auto-run] [--no-feedback] [--interval 5]`);
    process.exit(1);
  }
}

main().catch((err) => {
  console.error('[FATAL]', err.message);
  process.exit(1);
});
