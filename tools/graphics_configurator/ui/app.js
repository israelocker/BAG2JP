(() => {
  'use strict';

  const PRESET_ORDER = ['minimum', 'low', 'medium', 'high', 'ultra'];

  const FRAME_GEN_DESC = {
    off: 'Sin generación: deja el ritmo configurado por el lanzador.',
    '60': '60 FPS estables sincronizados a la pantalla, sin interpolar.',
    '120': 'Duplica: dos imágenes por fotograma del juego (120 FPS).'
  };

  const state = {
    catalog: [],
    hardware: null,
    recommendation: null,
    initial: null,
    current: {
      preset: 'ultra',
      renderer: 'vulkan',
      external_frame_gen: true,
      frame_gen_multiplier: '60',
      mods: null,
      render_thread: true
    },
    gameExeFound: true,
    busy: false
  };

  const el = {
    headerPillText: document.getElementById('headerPillText'),
    btnAutodetect: document.getElementById('btnAutodetect'),
    hwGpuName: document.getElementById('hwGpuName'),
    hwGpuSub: document.getElementById('hwGpuSub'),
    hwCpuValue: document.getElementById('hwCpuValue'),
    hwCpuSub: document.getElementById('hwCpuSub'),
    hwRamValue: document.getElementById('hwRamValue'),
    hwRamSub: document.getElementById('hwRamSub'),
    hwDispValue: document.getElementById('hwDispValue'),
    hwDispSub: document.getElementById('hwDispSub'),
    autoBanner: document.getElementById('autoBanner'),
    autoBannerText: document.getElementById('autoBannerText'),
    btnCloseBanner: document.getElementById('btnCloseBanner'),
    customBadge: document.getElementById('customBadge'),
    presetsGrid: document.getElementById('presetsGrid'),
    btnToggleDetail: document.getElementById('btnToggleDetail'),
    detailArrow: document.getElementById('detailArrow'),
    detailInline: document.getElementById('detailInline'),
    detailPanel: document.getElementById('detailPanel'),
    detailKvGrid: document.getElementById('detailKvGrid'),
    engineApiBadge: document.getElementById('engineApiBadge'),
    btnEngineVulkan: document.getElementById('btnEngineVulkan'),
    btnEngineOpengl: document.getElementById('btnEngineOpengl'),
    tagVulkanRec: document.getElementById('tagVulkanRec'),
    tagOpenglRec: document.getElementById('tagOpenglRec'),
    engineDesc: document.getElementById('engineDesc'),
    vulkanWarningBox: document.getElementById('vulkanWarningBox'),
    fgButtons: Array.from(document.querySelectorAll('[data-fg]')),
    frameGenDesc: document.getElementById('frameGenDesc'),
    monitorHzHint: document.getElementById('monitorHzHint'),
    btnReset: document.getElementById('btnReset'),
    dirtyStatus: document.getElementById('dirtyStatus'),
    btnSave: document.getElementById('btnSave'),
    btnSaveAndPlay: document.getElementById('btnSaveAndPlay'),
    btnSoundToggle: document.getElementById('btnSoundToggle'),
    soundLabel: document.getElementById('soundLabel'),
    toast: document.getElementById('toast'),
    unsavedModal: document.getElementById('unsavedModal'),
    btnModalCancel: document.getElementById('btnModalCancel'),
    btnModalDiscard: document.getElementById('btnModalDiscard'),
    btnModalSaveExit: document.getElementById('btnModalSaveExit')
  };

  let toastTimer = null;

  // --- AUTHENTIC BUST A GROOVE 2 WEB AUDIO ENGINE ---
  const SOUND_STORAGE_KEY = 'bag2jp_config_sound_enabled';
  const audio = {
    ctx: null,
    master: null,
    bgmGain: null,
    sfxGain: null,
    buffers: {},
    bgmSource: null,
    enabled: (() => {
      try {
        const v = localStorage.getItem(SOUND_STORAGE_KEY);
        return v === null ? true : v === 'true';
      } catch {
        return true;
      }
    })(),
    ready: false,
    started: false,
    lastNavTime: 0,
    lastHoveredEl: null
  };

  function updateSoundButtonUI() {
    if (!el.btnSoundToggle) return;
    el.btnSoundToggle.setAttribute('aria-pressed', audio.enabled ? 'true' : 'false');
    el.btnSoundToggle.classList.toggle('muted', !audio.enabled);
    el.btnSoundToggle.title = audio.enabled ? 'Silenciar sonido (M)' : 'Activar sonido (M)';
    const onIcon = el.btnSoundToggle.querySelector('.icon-sound-on');
    const offIcon = el.btnSoundToggle.querySelector('.icon-sound-off');
    if (onIcon) onIcon.classList.toggle('hidden', !audio.enabled);
    if (offIcon) offIcon.classList.toggle('hidden', audio.enabled);
    if (el.soundLabel) el.soundLabel.textContent = audio.enabled ? 'ON' : 'OFF';
  }

  async function initAudioEngine() {
    updateSoundButtonUI();
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      audio.ctx = new AudioCtx({ latencyHint: 'interactive' });
      audio.master = audio.ctx.createGain();
      audio.bgmGain = audio.ctx.createGain();
      audio.sfxGain = audio.ctx.createGain();
      audio.master.gain.value = audio.enabled ? 1.0 : 0.0;
      audio.bgmGain.gain.value = 0.0;
      audio.sfxGain.gain.value = 0.22;
      audio.bgmGain.connect(audio.master);
      audio.sfxGain.connect(audio.master);
      audio.master.connect(audio.ctx.destination);

      const loadBuf = async (key, url) => {
        try {
          const resp = await fetch(url);
          if (!resp.ok) return;
          const ab = await resp.arrayBuffer();
          audio.buffers[key] = await audio.ctx.decodeAudioData(ab);
        } catch {}
      };

      // Decode tiny SFX FIRST so hover/click sounds are instant (<15 ms)
      await Promise.all([
        loadBuf('nav', 'audio/sfx_menu_nav.ogg'),
        loadBuf('accept', 'audio/sfx_menu_accept.ogg'),
        loadBuf('enter', 'audio/sfx_menu_enter.ogg'),
        loadBuf('memcard', 'audio/sfx_memcard_load.ogg')
      ]);
      audio.ready = true;
      if (audio.enabled && !audio.started) {
        audio.started = true;
        playSfx('enter');
      }

      // Decode full-length BGM asynchronously without blocking hover SFX
      loadBuf('bgm', 'audio/bgm_menu.ogg').then(() => {
        if (audio.enabled) startMenuAudio(false);
      });
    } catch {}
  }

  function startMenuAudio(playEnterSfx) {
    if (!audio.ready || !audio.ctx || !audio.enabled) return;
    if (audio.ctx.state === 'suspended') {
      audio.ctx.resume().catch(() => {});
    }
    audio.started = true;
    if (playEnterSfx && audio.buffers.enter) {
      playSfx('enter');
    }
    if (!audio.bgmSource && audio.buffers.bgm) {
      const src = audio.ctx.createBufferSource();
      src.buffer = audio.buffers.bgm;
      src.loop = true;
      src.connect(audio.bgmGain);
      const now = audio.ctx.currentTime;
      audio.bgmGain.gain.cancelScheduledValues(now);
      audio.bgmGain.gain.setValueAtTime(0.0001, now);
      audio.bgmGain.gain.linearRampToValueAtTime(0.32, now + 0.35);
      src.start(now);
      audio.bgmSource = src;
    }
  }

  function stopBgm(fadeSec = 0.12) {
    if (!audio.ctx || !audio.bgmSource) return;
    const now = audio.ctx.currentTime;
    const src = audio.bgmSource;
    audio.bgmSource = null;
    try {
      audio.bgmGain.gain.cancelScheduledValues(now);
      audio.bgmGain.gain.setValueAtTime(audio.bgmGain.gain.value, now);
      audio.bgmGain.gain.linearRampToValueAtTime(0.0001, now + fadeSec);
      src.stop(now + fadeSec + 0.03);
    } catch {}
  }

  function playSfx(name) {
    if (!audio.enabled || !audio.ready || !audio.ctx || !audio.buffers[name]) return;
    if (audio.ctx.state === 'suspended') {
      audio.ctx.resume().catch(() => {});
    }
    try {
      const src = audio.ctx.createBufferSource();
      src.buffer = audio.buffers[name];
      src.connect(audio.sfxGain);
      src.start(0);
    } catch {}
  }

  function playNavSfx(targetEl) {
    const now = performance.now();
    if (targetEl && targetEl === audio.lastHoveredEl) return;
    if (now - audio.lastNavTime < 30) return;
    audio.lastNavTime = now;
    audio.lastHoveredEl = targetEl || null;
    playSfx('nav');
  }

  function toggleSound() {
    audio.enabled = !audio.enabled;
    try { localStorage.setItem(SOUND_STORAGE_KEY, audio.enabled ? 'true' : 'false'); } catch {}
    updateSoundButtonUI();
    if (!audio.ctx || !audio.master) return;
    const now = audio.ctx.currentTime;
    audio.master.gain.cancelScheduledValues(now);
    audio.master.gain.setValueAtTime(audio.master.gain.value, now);
    if (audio.enabled) {
      audio.master.gain.linearRampToValueAtTime(1.0, now + 0.06);
      startMenuAudio(false);
      playSfx('nav');
    } else {
      audio.master.gain.linearRampToValueAtTime(0.0, now + 0.06);
      stopBgm(0.06);
    }
  }

  document.addEventListener('visibilitychange', () => {
    if (!audio.ctx || !audio.bgmGain || !audio.enabled) return;
    const now = audio.ctx.currentTime;
    audio.bgmGain.gain.cancelScheduledValues(now);
    if (document.visibilityState === 'hidden') {
      audio.bgmGain.gain.linearRampToValueAtTime(0.04, now + 0.15);
    } else {
      audio.bgmGain.gain.linearRampToValueAtTime(0.32, now + 0.2);
    }
  });

  // Hover & keyboard focus navigation SFX (only on the 5 quality preset cards)
  const NAV_SELECTOR = '.preset-card';
  document.addEventListener('pointerenter', (ev) => {
    const item = ev.target && ev.target.closest ? ev.target.closest(NAV_SELECTOR) : null;
    if (item && !item.disabled) playNavSfx(item);
  }, true);
  document.addEventListener('pointerleave', (ev) => {
    const item = ev.target && ev.target.closest ? ev.target.closest(NAV_SELECTOR) : null;
    if (item && item === audio.lastHoveredEl) audio.lastHoveredEl = null;
  }, true);
  document.addEventListener('focusin', (ev) => {
    const item = ev.target && ev.target.closest ? ev.target.closest(NAV_SELECTOR) : null;
    if (item && !item.disabled) playNavSfx(item);
  });

  // Instant pointerdown click SFX (fires on press, not release = 0 ms delay!)
  const ACCEPT_SELECTOR = '.preset-card, #btnEngineVulkan, #btnEngineOpengl, .switch-row, #btnToggleDetail, #btnReset';
  const MEMCARD_SELECTOR = '#btnAutodetect, #btnSave, #btnSaveAndPlay';
  document.addEventListener('pointerdown', (ev) => {
    if (ev.button !== 0) return;
    if (ev.target && ev.target.closest) {
      const memBtn = ev.target.closest(MEMCARD_SELECTOR);
      if (memBtn && !memBtn.disabled) {
        playSfx('memcard');
        return;
      }
      const accBtn = ev.target.closest(ACCEPT_SELECTOR);
      if (accBtn && !accBtn.disabled) {
        playSfx('accept');
      }
    }
  }, true);

  if (el.btnSoundToggle) {
    el.btnSoundToggle.addEventListener('click', toggleSound);
  }

  function postToHost(payload) {
    if (window.chrome && window.chrome.webview) {
      window.chrome.webview.postMessage(payload);
    }
  }

  function showToast(msg, isError = false) {
    el.toast.textContent = msg;
    el.toast.classList.toggle('error', isError);
    el.toast.classList.remove('hidden');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      el.toast.classList.add('hidden');
    }, 2800);
  }

  function isDirty() {
    if (!state.initial) return false;
    return state.current.preset !== state.initial.preset ||
           state.current.renderer !== state.initial.renderer ||
           state.current.frame_gen_multiplier !== state.initial.frame_gen_multiplier;
  }

  function findPresetSpec(key) {
    return state.catalog.find(p => p.key === key) || null;
  }

  function formatGb(mb) {
    return (mb / 1024).toFixed(1) + ' GB';
  }

  function renderTelemetry() {
    const hw = state.hardware;
    if (!hw) return;

    const vramText = hw.gpu.dedicated_vram_mb >= 512
      ? formatGb(hw.gpu.dedicated_vram_mb) + ' VRAM'
      : 'Memoria compartida';
    el.hwGpuName.textContent = hw.gpu.name || 'GPU desconocida';
    el.hwGpuName.title = hw.gpu.name || '';
    el.hwGpuSub.textContent = (hw.gpu.is_integrated ? 'Integrada' : 'Dedicada') + ' · ' + vramText;

    el.hwCpuValue.textContent = `${hw.physical_cores}N / ${hw.logical_threads}H · ${hw.cpu_usage_percent}% uso`;
    el.hwCpuSub.textContent = hw.cpu_brand || 'Procesador';
    el.hwCpuSub.title = hw.cpu_brand || '';

    el.hwRamValue.textContent = `${formatGb(hw.avail_ram_mb)} / ${formatGb(hw.total_ram_mb)} disp.`;
    const hdOk = hw.total_ram_mb >= 7500 && hw.avail_ram_mb >= 1800;
    el.hwRamSub.textContent = hdOk ? 'Pack HD compatible' : 'RAM ajustada (ahorro HD)';
    el.hwRamSub.className = 'tele-sub ' + (hdOk ? 'tele-ok' : 'tele-warn');

    el.hwDispValue.textContent = `${hw.monitor_width}×${hw.monitor_height} · ${hw.monitor_refresh_hz} Hz`;
    if (hw.vulkan.hw_available) {
      el.hwDispSub.textContent = `Vulkan ${hw.vulkan.api_major}.${hw.vulkan.api_minor} ✓ · OpenGL ✓`;
      el.hwDispSub.className = 'tele-sub tele-ok';
      el.engineApiBadge.textContent = `Vulkan ${hw.vulkan.api_major}.${hw.vulkan.api_minor} disponible`;
    } else {
      el.hwDispSub.textContent = 'Vulkan ✗ · OpenGL ✓';
      el.hwDispSub.className = 'tele-sub tele-warn';
      el.engineApiBadge.textContent = 'Solo OpenGL por hardware';
    }
  }

  function renderPresets(pulseKey = null) {
    const recKey = state.recommendation ? state.recommendation.preset : null;
    el.presetsGrid.innerHTML = '';

    PRESET_ORDER.forEach((key, idx) => {
      const spec = findPresetSpec(key);
      if (!spec) return;

      const selected = state.current.preset === key;
      const isRec = recKey === key;

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'preset-card' + (selected ? ' selected' : '') + (pulseKey === key ? ' pulse' : '');
      btn.setAttribute('role', 'radio');
      btn.setAttribute('aria-checked', selected ? 'true' : 'false');
      btn.dataset.preset = key;

      let barsHtml = '';
      for (let b = 1; b <= 5; b++) {
        barsHtml += `<span class="bar b${b}${b <= idx + 1 ? ' active' : ''}"></span>`;
      }

      btn.innerHTML = `
        <div class="preset-top">
          <span class="preset-name">${spec.label}</span>
          ${isRec ? '<span class="rec-badge">★ Recom.</span>' : ''}
        </div>
        <div class="bars" aria-hidden="true">${barsHtml}</div>
        <div class="preset-res">${spec.res_badge}</div>
        <div class="preset-meta">
          <span>${spec.features_badge}</span>
          <span>${spec.filter_badge}</span>
        </div>
      `;

      btn.addEventListener('click', () => selectPreset(key));
      btn.addEventListener('keydown', (ev) => {
        if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') {
          ev.preventDefault();
          const next = PRESET_ORDER[(idx + 1) % PRESET_ORDER.length];
          selectPreset(next);
          el.presetsGrid.querySelector(`[data-preset="${next}"]`)?.focus();
        } else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') {
          ev.preventDefault();
          const prev = PRESET_ORDER[(idx - 1 + PRESET_ORDER.length) % PRESET_ORDER.length];
          selectPreset(prev);
          el.presetsGrid.querySelector(`[data-preset="${prev}"]`)?.focus();
        }
      });

      el.presetsGrid.appendChild(btn);
    });

    el.customBadge.classList.toggle('hidden', state.current.preset !== 'custom');
  }

  function renderDetail() {
    const spec = findPresetSpec(state.current.preset);
    const mods = spec ? spec.mods : state.current.mods;
    if (!mods) return;

    const rt = spec
      ? (spec.key === 'ultra' || spec.key === 'high' || spec.key === 'medium'
          ? true
          : (state.hardware ? state.hardware.logical_threads >= 4 : true))
      : state.current.render_thread;

    const resMap = { '4k': '4K (9×)', '1440p': '1440p (6×)', '1080p': '1080p (4×)', '720p': '720p (3×)', 'native': '240p (1×)' };
    const resStr = resMap[mods.internal_resolution] || mods.internal_resolution;
    const pgxpStr = mods.pgxp_enabled ? (mods.pgxp_culling ? 'PGXP + Culling' : 'PGXP') : 'Apagado';
    const hdStr = (mods.hd_textures_enabled && mods.hd_textures_replacements) ? 'Activadas' : 'Desactivadas';
    const introStr = mods.hd_intro_enabled ? 'Activado' : 'Desactivado';
    const rtStr = rt ? 'Activado' : 'Desactivado';

    el.detailInline.textContent = `${resStr} · ${pgxpStr} · HD ${hdStr} · ${mods.texture_filtering.toUpperCase()} · FMV ${mods.fmv_filtering} · Hilo render ${rtStr}`;

    el.detailKvGrid.innerHTML = `
      <div class="detail-kv"><span>Resolución interna</span><span>${resStr}</span></div>
      <div class="detail-kv"><span>Geometría PGXP</span><span>${pgxpStr}</span></div>
      <div class="detail-kv"><span>Texturas HD</span><span>${hdStr}</span></div>
      <div class="detail-kv"><span>Filtro texturas</span><span>${mods.texture_filtering}</span></div>
      <div class="detail-kv"><span>Suavizado / FMV</span><span>${mods.smoothing} / ${mods.fmv_filtering}</span></div>
      <div class="detail-kv"><span>Intro HD</span><span>${introStr}</span></div>
      <div class="detail-kv"><span>Hilo de render</span><span>${rtStr}</span></div>
      <div class="detail-kv"><span>RAM 8 MB (protegido)</span><span class="tele-ok">Siempre activo ✓</span></div>
    `;
  }

  function renderEngineAndFrameGen() {
    const isVk = state.current.renderer === 'vulkan';
    el.btnEngineVulkan.classList.toggle('active', isVk);
    el.btnEngineVulkan.setAttribute('aria-checked', isVk ? 'true' : 'false');
    el.btnEngineOpengl.classList.toggle('active', !isVk);
    el.btnEngineOpengl.setAttribute('aria-checked', !isVk ? 'true' : 'false');

    const vkRec = state.recommendation && state.recommendation.vulkan_recommended;
    el.tagVulkanRec.classList.toggle('hidden', !vkRec);
    el.tagOpenglRec.textContent = vkRec ? 'Compatibilidad' : '★ Recomendado';

    if (isVk) {
      el.engineDesc.textContent = 'Menor uso de CPU, compilación fluida y soporte nativo de texturas HD en GPU.';
    } else {
      el.engineDesc.textContent = 'Máxima compatibilidad con tarjetas gráficas antiguas o drivers sin Vulkan.';
    }

    const vkWarn = isVk && state.recommendation && state.recommendation.vulkan_warning;
    if (vkWarn) {
      el.vulkanWarningBox.textContent = '⚠ ' + state.recommendation.vulkan_warning;
      el.vulkanWarningBox.classList.remove('hidden');
    } else {
      el.vulkanWarningBox.classList.add('hidden');
    }

    const fgMult = (state.current.frame_gen_multiplier === '144') ? '120' : (state.current.frame_gen_multiplier || '60');
    for (const btn of el.fgButtons) {
      const on = btn.dataset.fg === fgMult;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
    }
    if (el.frameGenDesc) {
      el.frameGenDesc.textContent = FRAME_GEN_DESC[fgMult] || FRAME_GEN_DESC['60'];
    }

    const hzHint = state.recommendation && state.recommendation.monitor_hz_hint;
    if (hzHint) {
      el.monitorHzHint.textContent = hzHint;
      el.monitorHzHint.classList.remove('hidden');
    } else {
      el.monitorHzHint.classList.add('hidden');
    }
  }

  function renderStatus() {
    const spec = findPresetSpec(state.current.preset);
    const presetLabel = spec ? spec.label : 'Personalizado';
    const engineLabel = state.current.renderer === 'vulkan' ? 'Vulkan' : 'OpenGL';
    el.headerPillText.textContent = `${presetLabel} · ${engineLabel}`;

    const dirty = isDirty();
    el.btnReset.disabled = !dirty || state.busy;
    el.dirtyStatus.textContent = dirty ? 'Cambios sin guardar' : 'Sin cambios pendientes';
    el.dirtyStatus.classList.toggle('dirty', dirty);
    el.btnSave.disabled = state.busy;
    el.btnSaveAndPlay.disabled = state.busy || !state.gameExeFound;
    el.btnAutodetect.disabled = state.busy;
  }

  function renderAll(pulseKey = null) {
    renderTelemetry();
    renderPresets(pulseKey);
    renderDetail();
    renderEngineAndFrameGen();
    renderStatus();
  }

  function selectPreset(key) {
    state.current.preset = key;
    renderPresets();
    renderDetail();
    renderStatus();
  }

  function selectEngine(engine) {
    state.current.renderer = engine === 'vulkan' ? 'vulkan' : 'opengl';
    renderEngineAndFrameGen();
    renderStatus();
  }

  function sendSave(andPlay) {
    if (state.busy) return;
    state.busy = true;
    renderStatus();
    const payload = {
      action: andPlay ? 'save_and_play' : 'save',
      preset: state.current.preset,
      renderer: state.current.renderer,
      external_frame_gen: state.current.frame_gen_multiplier !== 'off',
      frame_gen_multiplier: state.current.frame_gen_multiplier
    };
    if (andPlay && audio.enabled && audio.ready) {
      stopBgm(0.20);
      setTimeout(() => postToHost(payload), 480);
    } else {
      if (andPlay) stopBgm(0.08);
      postToHost(payload);
    }
  }

  // Event listeners
  el.btnAutodetect.addEventListener('click', () => {
    if (state.busy) return;
    state.busy = true;
    renderStatus();
    postToHost({ action: 'autodetect' });
  });

  el.btnCloseBanner.addEventListener('click', () => {
    el.autoBanner.classList.add('hidden');
  });

  el.btnToggleDetail.addEventListener('click', () => {
    const open = el.detailPanel.classList.toggle('hidden') === false;
    el.detailArrow.classList.toggle('open', open);
    el.btnToggleDetail.setAttribute('aria-expanded', open ? 'true' : 'false');
  });

  el.btnEngineVulkan.addEventListener('click', () => selectEngine('vulkan'));
  el.btnEngineOpengl.addEventListener('click', () => selectEngine('opengl'));

  for (const btn of el.fgButtons) {
    btn.addEventListener('click', () => {
      state.current.frame_gen_multiplier = btn.dataset.fg;
      state.current.external_frame_gen = btn.dataset.fg !== 'off';
      renderEngineAndFrameGen();
      renderStatus();
    });
  }

  el.btnReset.addEventListener('click', () => {
    if (!state.initial) return;
    state.current.preset = state.initial.preset;
    state.current.renderer = state.initial.renderer;
    state.current.frame_gen_multiplier = state.initial.frame_gen_multiplier;
    state.current.external_frame_gen = state.initial.frame_gen_multiplier !== 'off';
    renderAll();
    showToast('Cambios restaurados');
  });

  el.btnSave.addEventListener('click', () => sendSave(false));
  el.btnSaveAndPlay.addEventListener('click', () => sendSave(true));

  el.btnModalCancel.addEventListener('click', () => {
    el.unsavedModal.classList.add('hidden');
  });
  el.btnModalDiscard.addEventListener('click', () => {
    el.unsavedModal.classList.add('hidden');
    postToHost({ action: 'close_window' });
  });
  el.btnModalSaveExit.addEventListener('click', () => {
    el.unsavedModal.classList.add('hidden');
    postToHost({
      action: 'save_and_close',
      preset: state.current.preset,
      renderer: state.current.renderer,
      external_frame_gen: state.current.frame_gen_multiplier !== 'off',
      frame_gen_multiplier: state.current.frame_gen_multiplier
    });
  });

  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape') {
      if (!el.unsavedModal.classList.contains('hidden')) {
        el.unsavedModal.classList.add('hidden');
      } else if (isDirty()) {
        el.unsavedModal.classList.remove('hidden');
      } else {
        postToHost({ action: 'close_window' });
      }
    } else if ((ev.key === 'm' || ev.key === 'M') && !ev.ctrlKey && !ev.altKey && !ev.metaKey) {
      ev.preventDefault();
      toggleSound();
    } else if (ev.key === 'Enter' && el.unsavedModal.classList.contains('hidden')) {
      const tag = document.activeElement ? document.activeElement.tagName : '';
      if (tag !== 'BUTTON' && tag !== 'INPUT') {
        ev.preventDefault();
        sendSave(false);
      }
    }
  });

  // Host message handler
  if (window.chrome && window.chrome.webview) {
    window.chrome.webview.addEventListener('message', (event) => {
      const msg = event.data;
      if (!msg || !msg.type) return;

      if (msg.type === 'init_result') {
        state.catalog = msg.presets_catalog || [];
        state.hardware = msg.hardware_snapshot || null;
        state.recommendation = msg.auto_recommendation || null;
        state.gameExeFound = msg.game_exe_found !== false;
        const cfg = msg.config_state || {};
        const rawFg = cfg.frame_gen_multiplier || (cfg.external_frame_gen ? '60' : 'off');
        const fgMult = (rawFg === '144') ? '120' : rawFg;
        state.current = {
          preset: cfg.effective_preset || 'ultra',
          renderer: cfg.renderer || 'vulkan',
          external_frame_gen: fgMult !== 'off',
          frame_gen_multiplier: fgMult,
          mods: cfg.mods || null,
          render_thread: cfg.render_thread !== false
        };
        state.initial = {
          preset: state.current.preset,
          renderer: state.current.renderer,
          frame_gen_multiplier: state.current.frame_gen_multiplier
        };
        state.busy = false;
        renderAll();
      } else if (msg.type === 'autodetect_result') {
        state.hardware = msg.hardware_snapshot || state.hardware;
        state.recommendation = msg.auto_recommendation || state.recommendation;
        if (state.recommendation) {
          state.current.preset = state.recommendation.preset;
          state.current.renderer = state.recommendation.renderer;
          if (state.recommendation.frame_gen_multiplier) {
            state.current.frame_gen_multiplier = state.recommendation.frame_gen_multiplier;
            state.current.external_frame_gen = state.recommendation.frame_gen_multiplier !== 'off';
          }
          el.autoBannerText.textContent = `${state.recommendation.quality_reason} ${state.recommendation.engine_reason}`;
          el.autoBanner.classList.remove('hidden');
        }
        state.busy = false;
        renderAll(state.current.preset);
        showToast('Equipo analizado y perfil recomendado aplicado');
      } else if (msg.type === 'save_result') {
        state.busy = false;
        if (msg.ok) {
          state.initial = {
            preset: state.current.preset,
            renderer: state.current.renderer,
            frame_gen_multiplier: state.current.frame_gen_multiplier
          };
          renderStatus();
          showToast('Configuración guardada correctamente');
        } else {
          renderStatus();
          showToast(msg.error || 'Error al guardar la configuración', true);
        }
      } else if (msg.type === 'request_close') {
        if (isDirty()) {
          el.unsavedModal.classList.remove('hidden');
        } else {
          postToHost({ action: 'close_window' });
        }
      }
    });
  }

  // Request initial state from C++ host & initialize BAG2 audio engine
  initAudioEngine();
  postToHost({ action: 'init' });
})();
