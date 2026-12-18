(function () {
  'use strict';

  const ARROW_UP = [12, 4, 19, 11, 12.35, 4.35, 12.35, 20, 11.65, 20, 11.65, 4.35, 5, 11];
  const SQUARE = [12, 6, 18, 6, 18, 12, 18, 18, 6, 18, 6, 12, 6, 6];
  const LINE = 22;
  const LIGHT_DURATION = 340;

  const VERTEX = `#version 300 es
out vec2 uv;
void main(){
  vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  uv = p;
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

  const FRAGMENT = `#version 300 es
precision highp float;
in vec2 uv;
uniform float time;
uniform float power;
uniform vec3 accent;
out vec4 fragColor;

float grain(vec2 p) {
  return fract(52.982 * fract(dot(p, vec2(0.06711,0.00584))));
}

void main(){
  float t = time * 0.75;
  float x = uv.x;
  float y = uv.y;
  float edge = pow(abs(x * 2.0 - 1.0), 3.0);
  float z = y / (0.27 + edge * 0.5 + power * 0.10);
  float flute = fract(uv.x * 64.0 + y * (2.9 * x - 1.45)) - 0.5;
  float lens = flute / sqrt(0.35 - flute * flute);
  float a = x * 7.0 + 1.25 * sin(x * 3.2 + t) + 0.15 * lens;
  float v = z * 2.3 - a - 0.95 * sin(1.7 * a - t - z) + sin(t) * 2.2;
  float f = 0.5 + 0.5 * cos(v * 2.0);
  float shine = pow(f, 7.0) * (0.4 + 0.3 * cos(a + 1.6 * t));
  float light = 0.23 + f * 0.72 + shine + 0.085 * lens;
  light *= exp(-z * 1.72) * (1.4 + power * 0.84);
  float bloom = smoothstep(0.64, 2.1, light);
  vec3 c = mix(accent * vec3(0.58,0.32,0.9), accent, smoothstep(0.0,0.6,light));
  c = mix(c, vec3(0.88,0.82,1.0), bloom);
  float alpha = (1.0 - exp(-light * 1.35)) * (1.0 - smoothstep(0.18, 0.79, y));
  alpha *= 1.0 - 0.56 * smoothstep(0.055, 0.25, y);
  alpha += (grain(gl_FragCoord.xy)-0.5) * 0.12 * smoothstep(0.0,0.18,alpha);
  fragColor = vec4(c, clamp(alpha,0.0,1.0));
}`;

  const mix = (a, b, t) => a + (b - a) * t;
  const pathAt = (a, b, t) => {
    let d = '';
    for (let i = 0; i < a.length; i += 2) {
      d += `${i ? 'L' : 'M'}${mix(a[i], b[i], t).toFixed(2)} ${mix(a[i + 1], b[i + 1], t).toFixed(2)}`;
    }
    return `${d}Z`;
  };
  const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - ((-2 * t + 2) ** 3) / 2);

  function parseToken(draft) {
    const m = /(^|\s)([@/])([\w-]*)$/.exec(draft);
    if (!m) return null;
    return { kind: m[2] === '@' ? 'at' : 'slash', query: m[3].toLowerCase(), start: m.index + m[1].length };
  }

  function esc(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function initPromptBar(container, opts) {
    if (!container) return null;
    const config = Object.assign({
      placeholder: 'Tell me your skills or ask for career advice...',
      sources: [
        { key: 'data', name: 'Data & Analytics', description: 'Python, SQL, Excel, Visualization', fill: 'Python, SQL, Excel, Data Visualization' },
        { key: 'frontend', name: 'Frontend Web', description: 'HTML, CSS, JavaScript, React', fill: 'HTML, CSS, JavaScript, React' },
        { key: 'backend', name: 'Backend & APIs', description: 'Python, RESTful APIs, SQL, Database Design', fill: 'Python, RESTful APIs, SQL, Database Design' }
      ],
      commands: [
        { key: 'suggest', name: '/suggest', description: 'Suggest careers from my skills' },
        { key: 'compare', name: '/compare', description: 'Compare the top two roles' },
        { key: 'next', name: '/next', description: 'What skill should I learn next?' },
        { key: 'clear', name: '/clear', description: 'Start a fresh conversation' }
      ],
      models: [
        { key: 'auto', name: 'CareerPath AI', tag: 'Grounded RAG' }
      ],
      modelSelectable: false,
      efforts: ['Low', 'Medium', 'High', 'Extra', 'Max'],
      defaultEffort: 'Max',
      sparkColor: '#905bff',
      sparkBoost: 1,
      radius: 22,
      maxRows: 5,
      morphDuration: 240,
      squash: 0.12,
      tilt: 8,
      pressScale: 0.96,
      onSend: null,
      onStop: null,
      onClear: null
    }, opts || {});

    const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let busy = false;
    let draft = '';
    let modelIdx = 0;
    let effortIdx = Math.max(0, config.efforts.indexOf(config.defaultEffort));
    if (effortIdx < 0) effortIdx = config.efforts.length - 1;
    let openMenu = null; // 'at' | 'slash' | 'model' | 'effort' | null
    let plusOpen = false;
    let modelOpen = false;
    let effortOpen = false;
    let dismissed = false;
    let cursor = 0;
    let charge = 0;
    let morphVal = 0;
    let morphAnim = 0;

    container.className = 'prompt-bar';
    container.style.setProperty('--pb-bg', 'rgba(11, 13, 24, 0.94)');
    container.style.setProperty('--pb-ink', '#fafafa');
    container.style.setProperty('--pb-menu', '#111424');
    container.style.setProperty('--pb-w', '100%');
    container.style.setProperty('--pb-radius', `${config.radius}px`);
    container.style.setProperty('--pb-spark', config.sparkColor);
    container.style.setProperty('--pb-fade', `${LIGHT_DURATION}ms cubic-bezier(0.32, 0, 0.18, 1)`);
    container.style.setProperty('--pb-press', String(config.pressScale));
    container.style.setProperty(
      '--pb-fill',
      'linear-gradient(110deg, color-mix(in srgb, var(--pb-spark) 72%, #221153), var(--pb-spark) 40%, color-mix(in srgb, var(--pb-spark) 75%, white) 60%, var(--pb-spark) 75%, color-mix(in srgb, var(--pb-spark) 68%, #221153))'
    );

    const canSelectModel = config.modelSelectable !== false && config.models.length > 1;
    const modelHtml = canSelectModel
      ? `<button type="button" class="prompt-bar__pick" data-pb-model aria-haspopup="listbox" aria-label="Choose model">
            <span data-pb-model-label></span>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>
          </button>`
      : `<span class="prompt-bar__pick" style="cursor:default;pointer-events:none;opacity:0.88;" aria-label="Model">
            <span data-pb-model-label></span>
          </span>`;

    container.innerHTML = `
      <div class="prompt-bar__menu d-none" role="listbox"></div>
      <div class="prompt-bar__field">
        <canvas class="prompt-bar__light" width="896" height="200" aria-hidden="true"></canvas>
        <textarea class="prompt-bar__input" rows="1" placeholder="${esc(config.placeholder)}" aria-label="Message CareerPath AI"></textarea>
        <div class="prompt-bar__bar">
          <button type="button" class="prompt-bar__tool" data-pb-plus aria-label="Skill presets and sources">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
          </button>
          ${modelHtml}
          <button type="button" class="prompt-bar__pick" data-pb-effort aria-haspopup="dialog" aria-label="Choose effort">
            <span data-pb-effort-label></span>
          </button>
          <span class="prompt-bar__spacer"></span>
          <button type="button" class="prompt-bar__send" disabled aria-label="Send">
            <svg class="prompt-bar__glyph" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linejoin="round">
              <path d="${pathAt(ARROW_UP, SQUARE, 0)}" />
            </svg>
          </button>
        </div>
      </div>
    `;

    const menuEl = container.querySelector('.prompt-bar__menu');
    const lightCanvas = container.querySelector('.prompt-bar__light');
    const inputEl = container.querySelector('.prompt-bar__input');
    const plusBtn = container.querySelector('[data-pb-plus]');
    const modelBtn = container.querySelector('[data-pb-model]');
    const modelLabel = container.querySelector('[data-pb-model-label]');
    const effortBtn = container.querySelector('[data-pb-effort]');
    const effortLabel = container.querySelector('[data-pb-effort-label]');
    const sendBtn = container.querySelector('.prompt-bar__send');
    const glyphSvg = container.querySelector('.prompt-bar__glyph');
    const glyphPath = glyphSvg.querySelector('path');

    // --- WebGL2 Fluted Glass Wave Shader ---
    let glRaf = 0;
    let glVisible = true;
    let glProgram = null;
    let glTimeLoc = null;
    let glPowerLoc = null;
    const gl = lightCanvas.getContext('webgl2', { premultipliedAlpha: false, antialias: false, depth: false });
    if (gl) {
      const next = gl.createProgram();
      if (next) {
        const attach = (type, src) => {
          const sh = gl.createShader(type);
          if (!sh) return;
          gl.shaderSource(sh, src);
          gl.compileShader(sh);
          gl.attachShader(next, sh);
          gl.deleteShader(sh);
        };
        attach(gl.VERTEX_SHADER, VERTEX);
        attach(gl.FRAGMENT_SHADER, FRAGMENT);
        gl.linkProgram(next);
        if (gl.getProgramParameter(next, gl.LINK_STATUS)) {
          glProgram = next;
          gl.useProgram(glProgram);
          glTimeLoc = gl.getUniformLocation(glProgram, 'time');
          glPowerLoc = gl.getUniformLocation(glProgram, 'power');
          const rgb = getComputedStyle(lightCanvas).color.match(/^rgba?\((\d+),\s*(\d+),\s*(\d+)/);
          const [r, g, b] = rgb ? rgb.slice(1).map(Number) : [144, 91, 255];
          gl.uniform3f(gl.getUniformLocation(glProgram, 'accent'), r / 255, g / 255, b / 255);
        }
      }
    }

    let glLast = 0;
    let glT = 0;
    let glEnergy = 0;
    const isMaxed = () => config.efforts.length > 1 && effortIdx === config.efforts.length - 1;
    const drawWave = (now) => {
      glRaf = 0;
      if (!gl || !glProgram || !glVisible || !isMaxed()) return;
      const dt = glLast ? Math.min((now - glLast) / 1000, 0.05) : 0;
      glLast = now;
      charge *= Math.exp(-3.2 * dt);
      glEnergy += (charge - glEnergy) * (1 - Math.exp(-12 * dt));
      glT += dt * (0.52 + glEnergy * 0.82);
      gl.uniform1f(glTimeLoc, glT);
      gl.uniform1f(glPowerLoc, glEnergy);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (!reduce && config.sparkBoost > 0) glRaf = requestAnimationFrame(drawWave);
    };

    const syncWave = () => {
      const maxed = isMaxed();
      container.style.setProperty(
        '--pb-accent',
        maxed ? 'color-mix(in srgb, var(--pb-spark) 62%, var(--pb-ink))' : '#fafafa'
      );
      if (maxed) {
        lightCanvas.setAttribute('data-on', '');
        effortBtn.setAttribute('data-max', '');
        if (!glRaf && glVisible) {
          glLast = 0;
          charge = reduce || config.sparkBoost <= 0 ? 0 : Math.max(charge, 0.65);
          glRaf = requestAnimationFrame(drawWave);
        }
      } else {
        lightCanvas.removeAttribute('data-on');
        effortBtn.removeAttribute('data-max');
        cancelAnimationFrame(glRaf);
        glRaf = 0;
      }
    };

    if (window.IntersectionObserver) {
      new IntersectionObserver(([entry]) => {
        glVisible = entry.isIntersecting;
        if (glVisible && isMaxed() && !glRaf) {
          glLast = 0;
          glRaf = requestAnimationFrame(drawWave);
        }
      }).observe(lightCanvas);
    }

    function morphSend(targetBusy) {
      cancelAnimationFrame(morphAnim);
      const startVal = morphVal;
      const endVal = targetBusy ? 1 : 0;
      if (startVal === endVal) return;
      if (reduce) {
        morphVal = endVal;
        glyphPath.setAttribute('d', pathAt(ARROW_UP, SQUARE, morphVal));
        glyphSvg.style.transform = '';
        return;
      }
      const dir = targetBusy ? 1 : -1;
      const t0 = performance.now();
      const step = (now) => {
        const p = Math.min(1, (now - t0) / config.morphDuration);
        const v = startVal + (endVal - startVal) * easeInOut(p);
        morphVal = v;
        glyphPath.setAttribute('d', pathAt(ARROW_UP, SQUARE, v));
        const goo = Math.sin(v * Math.PI);
        const sx = 1 - config.squash * goo;
        glyphSvg.style.transform = goo ? `rotate(${dir * config.tilt * goo}deg) scale(${sx}, ${1 / sx})` : '';
        if (p < 1) morphAnim = requestAnimationFrame(step);
      };
      morphAnim = requestAnimationFrame(step);
    }

    function syncControls() {
      const model = config.models[modelIdx] || config.models[0];
      modelLabel.textContent = model ? model.name : '';
      const level = config.efforts[effortIdx] || '';
      effortLabel.textContent = level;
      const canSend = draft.trim().length > 0;
      const armed = busy || canSend;
      sendBtn.disabled = !armed;
      sendBtn.setAttribute('aria-label', busy ? 'Stop' : 'Send');
      if (armed) sendBtn.setAttribute('data-armed', '');
      else sendBtn.removeAttribute('data-armed');
      if (busy) container.setAttribute('data-busy', '');
      else container.removeAttribute('data-busy');

      plusBtn.toggleAttribute('data-on', plusOpen);
      if (modelBtn) modelBtn.toggleAttribute('data-on', modelOpen);
      effortBtn.toggleAttribute('data-on', effortOpen);
      syncWave();
    }

    function getActiveList(kind, query) {
      if (kind === 'at') return config.sources.filter((s) => s.name.toLowerCase().includes(query));
      if (kind === 'slash') return config.commands.filter((c) => c.name.replace(/^\//, '').toLowerCase().startsWith(query));
      if (kind === 'model') return config.models;
      return [];
    }

    function renderMenu() {
      const token = dismissed || modelOpen || effortOpen ? null : parseToken(draft);
      openMenu = plusOpen ? 'at' : (token ? token.kind : (modelOpen ? 'model' : (effortOpen ? 'effort' : null)));
      if (!openMenu) {
        menuEl.classList.add('d-none');
        return;
      }
      menuEl.setAttribute('data-kind', openMenu);
      menuEl.classList.remove('d-none');

      if (openMenu === 'effort') {
        const level = config.efforts[effortIdx] || '';
        const frac = effortIdx / Math.max(1, config.efforts.length - 1);
        const maxed = isMaxed();
        const ticks = config.efforts.map((lbl, i) => {
          const left = (100 * i) / Math.max(1, config.efforts.length - 1);
          return `<span class="prompt-bar__tick" ${i <= effortIdx ? 'data-on' : ''} style="left:${left}%"></span>`;
        }).join('');
        menuEl.innerHTML = `
          <div class="prompt-bar__level"><span>${esc(level)}</span></div>
          <div class="prompt-bar__effort-track" role="slider" tabindex="0" aria-label="Reasoning effort" style="--pb-position:${frac}">
            <span class="prompt-bar__rail">
              <span class="prompt-bar__fill"><span class="prompt-bar__tint" ${maxed ? 'data-max' : ''}></span></span>
              ${ticks}
              <span class="prompt-bar__thumb"></span>
            </span>
          </div>
        `;
        const track = menuEl.querySelector('.prompt-bar__effort-track');
        const setFromX = (e) => {
          const rect = track.getBoundingClientRect();
          const k = Math.min(1, Math.max(0, (e.clientX - rect.left - 14) / Math.max(1, rect.width - 28)));
          const nextIdx = Math.round(k * (config.efforts.length - 1));
          if (nextIdx !== effortIdx) {
            effortIdx = nextIdx;
            syncControls();
            renderMenu();
          }
        };
        track.addEventListener('pointerdown', (e) => {
          track.setPointerCapture(e.pointerId);
          setFromX(e);
        });
        track.addEventListener('pointermove', (e) => {
          if (track.hasPointerCapture(e.pointerId)) setFromX(e);
        });
        return;
      }

      const query = plusOpen ? '' : (token ? token.query : '');
      const list = getActiveList(openMenu, query);
      cursor = Math.min(cursor, Math.max(0, list.length - 1));
      if (!list.length) {
        menuEl.innerHTML = `<div class="prompt-bar__empty">No matches for “${esc(query)}”</div>`;
        return;
      }
      menuEl.innerHTML = `<span class="prompt-bar__glow" aria-hidden="true"></span>` + list.map((row, i) => {
        const tag = openMenu === 'model' ? `<span class="prompt-bar__row-tag">${esc(row.tag)}</span><span class="prompt-bar__row-check" ${i === modelIdx ? 'data-on' : ''}>✓</span>` : '';
        return `
          <button type="button" class="prompt-bar__row" data-idx="${i}">
            <span class="prompt-bar__row-name">${esc(row.name)}</span>
            ${row.description ? `<span class="prompt-bar__row-desc">${esc(row.description)}</span>` : ''}
            ${tag}
          </button>
        `;
      }).join('');

      const glow = menuEl.querySelector('.prompt-bar__glow');
      const rows = menuEl.querySelectorAll('.prompt-bar__row');
      const highlight = (idx) => {
        cursor = idx;
        const r = rows[cursor];
        if (r && glow) {
          glow.style.top = `${r.offsetTop}px`;
          glow.style.height = `${r.offsetHeight}px`;
          glow.style.opacity = '1';
        }
      };
      highlight(cursor);
      rows.forEach((btn, i) => {
        btn.addEventListener('pointermove', () => highlight(i));
        btn.addEventListener('click', () => pickRow(list[i], token));
      });
    }

    function pickRow(row, token) {
      if (openMenu === 'model') {
        modelIdx = config.models.indexOf(row);
        modelOpen = false;
        syncControls();
        renderMenu();
        inputEl.focus();
        return;
      }
      if (openMenu === 'at' && row.fill) {
        draft = row.fill;
        inputEl.value = draft;
      } else if (openMenu === 'slash') {
        if (row.key === 'clear') {
          draft = '';
          inputEl.value = '';
          plusOpen = false;
          renderMenu();
          syncControls();
          config.onClear?.();
          return;
        }
        const head = token ? draft.slice(0, token.start) : draft;
        const map = {
          suggest: 'Suggest careers based on my skills: ',
          compare: 'Compare the top two career matches for me.',
          next: 'What skill should I learn next for my top match?'
        };
        draft = head + (map[row.key] || `${row.name} `);
        inputEl.value = draft;
      }
      plusOpen = false;
      dismissed = false;
      resizeInput();
      syncControls();
      renderMenu();
      inputEl.focus();
    }

    function resizeInput() {
      inputEl.style.height = '0px';
      const max = LINE * config.maxRows;
      inputEl.style.height = `${Math.min(inputEl.scrollHeight, max)}px`;
      inputEl.style.overflowY = inputEl.scrollHeight > max ? 'auto' : 'hidden';
    }

    function doSend() {
      const text = draft.trim();
      if (!text || busy) return;
      draft = '';
      inputEl.value = '';
      plusOpen = false;
      modelOpen = false;
      effortOpen = false;
      dismissed = false;
      resizeInput();
      syncControls();
      renderMenu();
      const model = config.models[modelIdx] || config.models[0];
      config.onSend?.(text, { model, effort: config.efforts[effortIdx] });
    }

    inputEl.addEventListener('input', () => {
      draft = inputEl.value;
      if (isMaxed() && !reduce && config.sparkBoost > 0) {
        charge = Math.min(1, charge + 0.42 * config.sparkBoost);
      }
      dismissed = false;
      plusOpen = false;
      modelOpen = false;
      effortOpen = false;
      cursor = 0;
      resizeInput();
      syncControls();
      renderMenu();
    });

    inputEl.addEventListener('keydown', (e) => {
      const list = openMenu && openMenu !== 'effort' ? getActiveList(openMenu, plusOpen ? '' : (parseToken(draft)?.query || '')) : [];
      if (openMenu && list.length) {
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
          e.preventDefault();
          cursor = (cursor + (e.key === 'ArrowDown' ? 1 : list.length - 1)) % list.length;
          renderMenu();
          return;
        }
        if ((e.key === 'Enter' && !e.shiftKey) || (e.key === 'Tab' && !e.shiftKey)) {
          e.preventDefault();
          pickRow(list[cursor], parseToken(draft));
          return;
        }
      }
      if (e.key === 'Escape' && openMenu) {
        e.preventDefault();
        dismissed = true;
        plusOpen = modelOpen = effortOpen = false;
        syncControls();
        renderMenu();
        return;
      }
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        doSend();
      }
    });

    plusBtn.addEventListener('click', () => {
      dismissed = true;
      modelOpen = false;
      effortOpen = false;
      plusOpen = !plusOpen;
      cursor = 0;
      syncControls();
      renderMenu();
      inputEl.focus();
    });

    if (modelBtn) {
      modelBtn.addEventListener('click', () => {
        dismissed = true;
        plusOpen = false;
        effortOpen = false;
        modelOpen = !modelOpen;
        cursor = modelIdx;
        syncControls();
        renderMenu();
        inputEl.focus();
      });
    }

    effortBtn.addEventListener('click', () => {
      dismissed = true;
      plusOpen = false;
      modelOpen = false;
      effortOpen = !effortOpen;
      syncControls();
      renderMenu();
    });

    sendBtn.addEventListener('pointerdown', () => {
      if (!sendBtn.disabled) sendBtn.setAttribute('data-pressed', '');
    });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach((evt) => {
      sendBtn.addEventListener(evt, () => sendBtn.removeAttribute('data-pressed'));
    });
    sendBtn.addEventListener('click', () => {
      if (busy) config.onStop?.();
      else doSend();
    });

    document.addEventListener('pointerdown', (e) => {
      if (!container.contains(e.target) && (plusOpen || modelOpen || effortOpen)) {
        plusOpen = modelOpen = effortOpen = false;
        dismissed = true;
        syncControls();
        renderMenu();
      }
    });

    resizeInput();
    syncControls();

    return {
      setBusy(nextBusy) {
        busy = Boolean(nextBusy);
        morphSend(busy);
        syncControls();
      },
      sendText(text) {
        draft = String(text || '');
        inputEl.value = draft;
        resizeInput();
        doSend();
      },
      setSources(nextSources) {
        config.sources = nextSources;
      }
    };
  }

  window.initPromptBar = initPromptBar;
})();
