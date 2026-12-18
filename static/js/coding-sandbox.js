(function () {
  'use strict';

  const PYODIDE_CDN = 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js';
  const SQLJS_CDN = 'https://cdnjs.cloudflare.com/ajax/libs/sql.js/1.10.3/sql-wasm.js';
  const SQLJS_BASE = 'https://cdnjs.cloudflare.com/ajax/libs/sql.js/1.10.3/';

  let pyWorker = null;
  let pyReadyPromise = null;
  let pyReqId = 0;
  const pyPending = new Map();

  let sqlPromise = null;

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function formatValue(val) {
    if (val === undefined) return 'undefined';
    try {
      return JSON.stringify(val);
    } catch (e) {
      return String(val);
    }
  }

  function deepEqual(a, b) {
    if (Object.is(a, b)) return true;
    if (typeof a !== typeof b || a === null || b === null) return false;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    if (Array.isArray(a)) {
      if (a.length !== b.length) return false;
      for (let i = 0; i < a.length; i++) {
        if (!deepEqual(a[i], b[i])) return false;
      }
      return true;
    }
    if (typeof a === 'object') {
      const ka = Object.keys(a).sort();
      const kb = Object.keys(b).sort();
      if (!deepEqual(ka, kb)) return false;
      return ka.every((k) => deepEqual(a[k], b[k]));
    }
    return false;
  }

  function runJavaScript(code, testCases) {
    return new Promise((resolve) => {
      const workerSource = `
        function deepEqual(a, b) {
          if (Object.is(a, b)) return true;
          if (typeof a !== typeof b || a === null || b === null) return false;
          if (Array.isArray(a) !== Array.isArray(b)) return false;
          if (Array.isArray(a)) {
            if (a.length !== b.length) return false;
            for (let i = 0; i < a.length; i++) if (!deepEqual(a[i], b[i])) return false;
            return true;
          }
          if (typeof a === 'object') {
            const ka = Object.keys(a).sort();
            const kb = Object.keys(b).sort();
            if (!deepEqual(ka, kb)) return false;
            return ka.every(k => deepEqual(a[k], b[k]));
          }
          return false;
        }
        self.onmessage = function(e) {
          const { code, testCases } = e.data;
          const logs = [];
          const fmt = (v) => {
            if (typeof v === 'string') return v;
            try { return JSON.stringify(v); } catch (_) { return String(v); }
          };
          const console = {
            log: (...args) => logs.push(args.map(fmt).join(' ')),
            warn: (...args) => logs.push('[warn] ' + args.map(fmt).join(' ')),
            error: (...args) => logs.push('[error] ' + args.map(fmt).join(' '))
          };
          try {
            const runner = new Function('console', code + '\\nreturn (expr) => eval(expr);');
            const evalExpr = runner(console);
            const results = (testCases || []).map(tc => {
              try {
                const actual = evalExpr(tc.expr);
                return {
                  label: tc.label,
                  passed: deepEqual(actual, tc.expected),
                  expected: tc.expected,
                  actual: actual
                };
              } catch (err) {
                return {
                  label: tc.label,
                  passed: false,
                  expected: tc.expected,
                  actual: 'Error: ' + err.message
                };
              }
            });
            self.postMessage({ stdout: logs.join('\\n'), results, error: null });
          } catch (err) {
            self.postMessage({ stdout: logs.join('\\n'), results: [], error: err.name + ': ' + err.message });
          }
        };
      `;
      const blobUrl = URL.createObjectURL(new Blob([workerSource], { type: 'application/javascript' }));
      const worker = new Worker(blobUrl);
      const timer = setTimeout(() => {
        worker.terminate();
        URL.revokeObjectURL(blobUrl);
        resolve({
          stdout: '',
          results: [],
          error: 'Execution timed out after 2.5s (check for infinite loops).'
        });
      }, 2500);

      worker.onmessage = (ev) => {
        clearTimeout(timer);
        worker.terminate();
        URL.revokeObjectURL(blobUrl);
        resolve(ev.data);
      };
      worker.onerror = (err) => {
        clearTimeout(timer);
        worker.terminate();
        URL.revokeObjectURL(blobUrl);
        resolve({ stdout: '', results: [], error: err.message || 'Worker execution error' });
      };
      worker.postMessage({ code, testCases });
    });
  }

  function ensurePyWorker() {
    if (pyWorker && pyReadyPromise) return pyReadyPromise;
    const workerSource = `
      importScripts('${PYODIDE_CDN}');
      let pyodide = null;
      async function boot() {
        pyodide = await loadPyodide();
      }
      const bootPromise = boot();
      self.onmessage = async function(e) {
        const { id, type, code, testCases } = e.data;
        try {
          await bootPromise;
          if (type === 'warmup') {
            self.postMessage({ id, ready: true });
            return;
          }
          pyodide.globals.set('_cp_user_code', code);
          pyodide.globals.set('_cp_tests_json', JSON.stringify(testCases || []));
          const outJson = await pyodide.runPythonAsync(\`
import io, json, sys, traceback

_buf = io.StringIO()
_old_out, _old_err = sys.stdout, sys.stderr
sys.stdout = _buf
sys.stderr = _buf
_ns = {}
_err = None
_results = []
try:
    exec(_cp_user_code, _ns)
    _tests = json.loads(_cp_tests_json)
    for _tc in _tests:
        try:
            _actual = eval(_tc['expr'], _ns)
            _expected = _tc['expected']
            _passed = (_actual == _expected)
            if isinstance(_actual, tuple):
                _actual = list(_actual)
            _results.append({
                'label': _tc['label'],
                'passed': bool(_passed),
                'expected': _expected,
                'actual': _actual,
            })
        except Exception as _te:
            _results.append({
                'label': _tc['label'],
                'passed': False,
                'expected': _tc['expected'],
                'actual': f'Error: {_te}',
            })
except Exception:
    _err = traceback.format_exc()
finally:
    sys.stdout = _old_out
    sys.stderr = _old_err

json.dumps({'stdout': _buf.getvalue(), 'results': _results, 'error': _err}, default=str)
          \`);
          self.postMessage({ id, payload: JSON.parse(outJson) });
        } catch (err) {
          self.postMessage({ id, payload: { stdout: '', results: [], error: err.message || String(err) } });
        }
      };
    `;
    const blobUrl = URL.createObjectURL(new Blob([workerSource], { type: 'application/javascript' }));
    pyWorker = new Worker(blobUrl);
    pyWorker.onmessage = (ev) => {
      const { id, payload, ready } = ev.data;
      const pending = pyPending.get(id);
      if (!pending) return;
      pyPending.delete(id);
      clearTimeout(pending.timer);
      pending.resolve(ready ? { ready: true } : payload);
    };
    pyWorker.onerror = (err) => {
      for (const [id, pending] of pyPending.entries()) {
        clearTimeout(pending.timer);
        pending.resolve({ stdout: '', results: [], error: err.message || 'Python runtime error' });
        pyPending.delete(id);
      }
      pyWorker = null;
      pyReadyPromise = null;
    };

    pyReadyPromise = new Promise((resolve) => {
      const id = ++pyReqId;
      const timer = setTimeout(() => {
        pyPending.delete(id);
        resolve({ ready: false });
      }, 20000);
      pyPending.set(id, { resolve, timer });
      pyWorker.postMessage({ id, type: 'warmup' });
    });
    return pyReadyPromise;
  }

  async function runPython(code, testCases, onStatus) {
    if (onStatus) onStatus('Loading Python runtime (Pyodide)...');
    await ensurePyWorker();
    if (onStatus) onStatus('Running Python...');
    return new Promise((resolve) => {
      const id = ++pyReqId;
      const timer = setTimeout(() => {
        pyPending.delete(id);
        if (pyWorker) {
          pyWorker.terminate();
          pyWorker = null;
          pyReadyPromise = null;
        }
        resolve({
          stdout: '',
          results: [],
          error: 'Execution timed out after 4s (check for infinite loops).'
        });
      }, 4000);
      pyPending.set(id, { resolve, timer });
      pyWorker.postMessage({ id, type: 'run', code, testCases });
    });
  }

  function loadSqlJs() {
    if (sqlPromise) return sqlPromise;
    sqlPromise = new Promise((resolve, reject) => {
      if (window.initSqlJs) {
        window.initSqlJs({ locateFile: (file) => SQLJS_BASE + file }).then(resolve).catch(reject);
        return;
      }
      const script = document.createElement('script');
      script.src = SQLJS_CDN;
      script.onload = () => {
        window.initSqlJs({ locateFile: (file) => SQLJS_BASE + file }).then(resolve).catch(reject);
      };
      script.onerror = () => reject(new Error('Failed to load SQL runtime from CDN.'));
      document.head.appendChild(script);
    });
    return sqlPromise;
  }

  async function runSql(code, setupSql, testCases, onStatus) {
    if (onStatus) onStatus('Loading SQL runtime...');
    const SQL = await loadSqlJs();
    if (onStatus) onStatus('Executing SQL query...');
    const db = new SQL.Database();
    try {
      if (setupSql) db.run(setupSql);
      const execResults = db.exec(code);
      const last = execResults.length ? execResults[execResults.length - 1] : { columns: [], values: [] };
      const results = (testCases || []).map((tc) => {
        const colsMatch = deepEqual(
          last.columns.map((c) => c.toLowerCase()),
          (tc.expected_columns || []).map((c) => c.toLowerCase())
        );
        const rowsMatch = deepEqual(last.values, tc.expected_rows || []);
        return {
          label: tc.label,
          passed: colsMatch && rowsMatch,
          expected: { columns: tc.expected_columns, rows: tc.expected_rows },
          actual: { columns: last.columns, rows: last.values }
        };
      });
      return {
        stdout: last.columns.length ? `Returned ${last.values.length} row(s).` : 'Query executed (0 rows returned).',
        table: last,
        results,
        error: null
      };
    } catch (err) {
      return { stdout: '', table: null, results: [], error: err.message || String(err) };
    } finally {
      db.close();
    }
  }

  function runHtmlCss(code, testCases) {
    const parser = new DOMParser();
    const doc = parser.parseFromString(code, 'text/html');
    const results = (testCases || []).map((tc) => {
      const el = doc.querySelector(tc.selector);
      let passed = false;
      let actual = el ? el.textContent.trim() : '(element not found)';
      if (tc.exists) {
        passed = !!el;
        actual = el ? 'Found <' + el.tagName.toLowerCase() + '>' : 'Not found';
      } else if (tc.non_empty) {
        passed = !!(el && el.textContent.trim().length > 0);
      } else if (tc.text_includes) {
        passed = !!(el && el.textContent.trim().toLowerCase().includes(tc.text_includes.toLowerCase()));
      }
      return {
        label: tc.label,
        passed,
        expected: tc.text_includes ? `contains "${tc.text_includes}"` : (tc.non_empty ? 'non-empty' : 'present'),
        actual
      };
    });
    return Promise.resolve({
      stdout: 'Rendered HTML/CSS preview below.',
      previewHtml: code,
      results,
      error: null
    });
  }

  function syncGutter(textarea, gutter) {
    const lines = textarea.value.split('\n').length;
    let text = '';
    for (let i = 1; i <= lines; i++) text += i + (i < lines ? '\n' : '');
    gutter.textContent = text;
    gutter.scrollTop = textarea.scrollTop;
  }

  function initLab(lab) {
    const cid = lab.getAttribute('data-challenge-id');
    const lang = lab.getAttribute('data-language');
    const starterCode = JSON.parse(lab.getAttribute('data-starter-code') || '""');
    const setupSql = JSON.parse(lab.getAttribute('data-setup-sql') || '""');
    const testCases = JSON.parse(lab.getAttribute('data-test-cases') || '[]');

    const textarea = lab.querySelector('.cp-code-textarea');
    const gutter = lab.querySelector('.cp-code-gutter');
    const runBtn = lab.querySelector('[data-action="run"]');
    const resetBtn = lab.querySelector('[data-action="reset"]');
    const hintBtn = lab.querySelector('[data-action="hint"]');
    const hintBox = lab.querySelector('.cp-code-hint-box');
    const statusEl = lab.querySelector('.cp-code-runtime-status');
    const consoleEl = lab.querySelector('.cp-code-console');
    const tableWrap = lab.querySelector('.cp-sql-table-wrap');
    const previewFrame = lab.querySelector('.cp-code-preview-frame');
    const testsList = lab.querySelector('.cp-code-tests-list');
    const summaryBadge = lab.querySelector('.cp-code-summary-badge');

    const passedInput = document.querySelector(`input[name="coding_passed_${cid}"]`);
    const scoreInput = document.querySelector(`input[name="coding_score_${cid}"]`);
    const ranInput = document.querySelector(`input[name="coding_ran_${cid}"]`);

    if (!textarea || !gutter || !runBtn) return;

    syncGutter(textarea, gutter);
    textarea.addEventListener('input', () => syncGutter(textarea, gutter));
    textarea.addEventListener('scroll', () => { gutter.scrollTop = textarea.scrollTop; });
    textarea.addEventListener('keydown', (e) => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const start = textarea.selectionStart;
        const end = textarea.selectionEnd;
        const indent = lang === 'python' ? '    ' : '  ';
        textarea.value = textarea.value.substring(0, start) + indent + textarea.value.substring(end);
        textarea.selectionStart = textarea.selectionEnd = start + indent.length;
        syncGutter(textarea, gutter);
      } else if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        runBtn.click();
      }
    });

    if (hintBtn && hintBox) {
      hintBtn.addEventListener('click', () => hintBox.classList.toggle('d-none'));
    }

    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        textarea.value = starterCode;
        syncGutter(textarea, gutter);
        if (consoleEl) {
          consoleEl.classList.remove('is-error');
          consoleEl.textContent = 'Click "Run Code" to execute and see output.';
        }
        if (tableWrap) tableWrap.classList.add('d-none');
        if (previewFrame) previewFrame.classList.add('d-none');
        if (testsList) testsList.innerHTML = '';
        if (summaryBadge) {
          summaryBadge.className = 'cp-status cp-status-pending cp-code-summary-badge';
          summaryBadge.textContent = 'Not Run';
        }
      });
    }

    const renderSqlTable = (table) => {
      if (!tableWrap) return;
      if (!table || !table.columns || !table.columns.length) {
        tableWrap.classList.add('d-none');
        tableWrap.innerHTML = '';
        return;
      }
      const head = table.columns.map((c) => `<th>${escapeHtml(c)}</th>`).join('');
      const rows = table.values
        .map((r) => `<tr>${r.map((cell) => `<td>${escapeHtml(cell)}</td>`).join('')}</tr>`)
        .join('');
      tableWrap.innerHTML = `<table class="cp-sql-table"><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table>`;
      tableWrap.classList.remove('d-none');
    };

    runBtn.addEventListener('click', async () => {
      runBtn.disabled = true;
      if (statusEl) statusEl.textContent = 'Running...';
      try {
        let res;
        const code = textarea.value;
        if (lang === 'javascript') {
          res = await runJavaScript(code, testCases);
        } else if (lang === 'python') {
          res = await runPython(code, testCases, (msg) => {
            if (statusEl) statusEl.textContent = msg;
          });
        } else if (lang === 'sql') {
          res = await runSql(code, setupSql, testCases, (msg) => {
            if (statusEl) statusEl.textContent = msg;
          });
        } else {
          res = await runHtmlCss(code, testCases);
        }

        if (consoleEl) {
          if (res.error) {
            consoleEl.classList.add('is-error');
            consoleEl.textContent = (res.stdout ? res.stdout + '\n' : '') + res.error;
          } else {
            consoleEl.classList.remove('is-error');
            consoleEl.textContent = res.stdout || '(no console output)';
          }
        }

        if (lang === 'sql') renderSqlTable(res.table);
        if (lang === 'html' && previewFrame) {
          previewFrame.srcdoc = res.previewHtml || '';
          previewFrame.classList.remove('d-none');
        }

        const results = res.results || [];
        const total = testCases.length;
        const passedCount = results.filter((r) => r.passed).length;

        if (testsList) {
          testsList.innerHTML = results
            .map((r) => {
              const cls = r.passed ? 'is-pass' : 'is-fail';
              const badge = r.passed
                ? '<span class="cp-status cp-status-met">PASS</span>'
                : '<span class="cp-status cp-status-gap">FAIL</span>';
              const detail = r.passed
                ? ''
                : `<div class="w-100 small text-muted mt-1">Expected <code>${escapeHtml(formatValue(r.expected))}</code>, got <code>${escapeHtml(formatValue(r.actual))}</code></div>`;
              return `<div class="cp-code-test-row ${cls}"><span>${escapeHtml(r.label)}</span>${badge}${detail}</div>`;
            })
            .join('');
        }

        if (summaryBadge) {
          if (res.error) {
            summaryBadge.className = 'cp-status cp-status-gap cp-code-summary-badge';
            summaryBadge.textContent = 'Error';
          } else if (total > 0 && passedCount === total) {
            summaryBadge.className = 'cp-status cp-status-met cp-code-summary-badge';
            summaryBadge.textContent = `${passedCount} / ${total} Passed`;
          } else {
            summaryBadge.className = 'cp-status cp-status-weak cp-code-summary-badge';
            summaryBadge.textContent = `${passedCount} / ${total} Passed`;
          }
        }

        if (ranInput) ranInput.value = '1';
        if (passedInput) passedInput.value = (!res.error && total > 0 && passedCount === total) ? '1' : '0';
        if (scoreInput) scoreInput.value = (!res.error && total > 0) ? (passedCount / total).toFixed(4) : '0';

        lab.dispatchEvent(new CustomEvent('cp:coding-updated', { bubbles: true }));
        if (statusEl) statusEl.textContent = 'Ready';
      } catch (err) {
        if (consoleEl) {
          consoleEl.classList.add('is-error');
          consoleEl.textContent = err.message || String(err);
        }
        if (statusEl) statusEl.textContent = 'Error';
      } finally {
        runBtn.disabled = false;
      }
    });
  }

  function boot() {
    const labs = document.querySelectorAll('.cp-code-lab');
    if (!labs.length) return;
    let hasPython = false;
    labs.forEach((lab) => {
      if (lab.getAttribute('data-language') === 'python') hasPython = true;
      initLab(lab);
    });
    if (hasPython) {
      ensurePyWorker();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
