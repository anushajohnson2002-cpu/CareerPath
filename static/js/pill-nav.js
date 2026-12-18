(function () {
  function clamp(value, min, max) {
    return Math.min(max, Math.max(min, value));
  }

  function readVar(element, name) {
    return parseFloat(getComputedStyle(element).getPropertyValue(name)) || 0;
  }

  function bindPillSlotHover(slot, onFocusChange) {
    function updateFill() {
      var reach = Math.ceil(2 * Math.sqrt(Math.pow(slot.offsetWidth / 2, 2) + Math.pow(slot.offsetHeight, 2))) + 2;
      if (reach > 4) slot.style.setProperty('--pn-fill', reach + 'px');
    }

    slot.addEventListener('pointerenter', function (event) {
      if (event.pointerType === 'touch') return;
      updateFill();
      slot.setAttribute('data-lit', '');
      slot.setAttribute('data-hover', '');
      if (onFocusChange) onFocusChange(true);
    });

    slot.addEventListener('pointerleave', function () {
      slot.removeAttribute('data-lit');
      slot.removeAttribute('data-hover');
      if (onFocusChange) onFocusChange(false);
    });

    slot.addEventListener('focusin', function (event) {
      var visible = event.target && event.target.matches && event.target.matches(':focus-visible');
      if (!visible) return;
      updateFill();
      slot.setAttribute('data-lit', '');
      slot.setAttribute('data-hover', '');
    });

    slot.addEventListener('focusout', function () {
      slot.removeAttribute('data-lit');
      slot.removeAttribute('data-hover');
    });

    return updateFill;
  }

  function initPillNav(root) {
    if (!root || root.__pillNavInit) return;
    root.__pillNavInit = true;

    var host = root.closest('.cp-pill-nav-host') || document;
    var bar = root.querySelector('.pill-nav__bar');
    var track = root.querySelector('.pill-nav__track');
    var dot = root.querySelector('.pill-nav__dot');
    var logo = root.querySelector('.pill-nav__logo');
    var logoLink = root.querySelector('.pill-nav__logo-link');
    var mark = root.querySelector('.pill-nav__mark');
    var toggleBtn = root.querySelector('.pill-nav__toggle');
    var measureEl = root.querySelector('.pill-nav__measure');
    var measureList = root.querySelector('.pill-nav__measure-list');
    var slots = Array.prototype.slice.call(root.querySelectorAll('.pill-nav__slot'));
    var submenus = Array.prototype.slice.call(host.querySelectorAll('.cp-pill-submenu[data-submenu-panel]'));
    var mobileSubTriggers = Array.prototype.slice.call(root.querySelectorAll('[data-mobile-submenu-target]'));

    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var activeIndex = slots.findIndex(function (slot) {
      var item = slot.querySelector('.pill-nav__item');
      return item && item.getAttribute('aria-current') === 'page';
    });

    var state = {
      dotX: 0,
      dotVelocity: 0,
      dotAlpha: 0,
      hover: -1
    };
    var rects = [];
    var raf = 0;
    var last = 0;
    var openSubmenuId = null;
    var closeTimer = 0;

    function cancelCloseTimer() {
      if (closeTimer) {
        clearTimeout(closeTimer);
        closeTimer = 0;
      }
    }

    function scheduleClose() {
      cancelCloseTimer();
      closeTimer = setTimeout(closeAllSubmenus, 160);
    }

    function closeAllSubmenus() {
      cancelCloseTimer();
      openSubmenuId = null;
      submenus.forEach(function (panel) {
        panel.classList.remove('is-open');
      });
      slots.forEach(function (slot) {
        slot.removeAttribute('data-submenu-open');
        var btn = slot.querySelector('.pill-nav__item[aria-expanded]');
        if (btn) btn.setAttribute('aria-expanded', 'false');
      });
    }

    function showSubmenu(id, triggerSlot) {
      cancelCloseTimer();
      if (!id) return;
      if (openSubmenuId === id) return;
      closeAllSubmenus();
      var panel = host.querySelector('.cp-pill-submenu[data-submenu-panel="' + id + '"]');
      if (!panel) return;
      openSubmenuId = id;
      panel.classList.add('is-open');
      if (triggerSlot) {
        triggerSlot.setAttribute('data-submenu-open', '');
        var btn = triggerSlot.querySelector('.pill-nav__item[aria-expanded]');
        if (btn) btn.setAttribute('aria-expanded', 'true');
        var container = host.querySelector('.container');
        if (container) {
          var hostRect = container.getBoundingClientRect();
          var btnRect = triggerSlot.getBoundingClientRect();
          var panelW = panel.offsetWidth || 220;
          var halfW = panelW / 2;
          var rawCenter = btnRect.left + btnRect.width / 2 - hostRect.left;
          var clampedCenter = clamp(rawCenter, halfW + 8, Math.max(halfW + 8, hostRect.width - halfW - 8));
          panel.style.left = clampedCenter + 'px';
        }
      }
    }

    function toggleSubmenu(id, triggerSlot) {
      if (!id) return;
      if (openSubmenuId === id) {
        closeAllSubmenus();
      } else {
        showSubmenu(id, triggerSlot);
      }
    }

    function measure() {
      if (!track) return;
      slots.forEach(function (slot, index) {
        rects[index] = { left: slot.offsetLeft, width: slot.offsetWidth };
        var reach = Math.ceil(2 * Math.sqrt(Math.pow(slot.offsetWidth / 2, 2) + Math.pow(slot.offsetHeight, 2))) + 2;
        slot.style.setProperty('--pn-fill', reach + 'px');
      });
    }

    function renderDot() {
      if (!dot) return;
      var pull = clamp(Math.abs(state.dotVelocity) / 700, 0, 2.2);
      dot.style.transform = 'translate3d(' + state.dotX + 'px, 0, 0) scaleX(' + (1 + pull) + ')';
      dot.style.opacity = String(state.dotAlpha);
    }

    function tick(now) {
      raf = 0;
      var dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60;
      last = now;
      var busy = false;
      var dotTarget = activeIndex >= 0 ? rects[activeIndex] : null;
      if (dotTarget && !root.hasAttribute('data-collapsed')) {
        var center = dotTarget.left + dotTarget.width / 2;
        if (state.dotAlpha < 0.02) {
          state.dotX = center;
          state.dotVelocity = 0;
        }
        if (reduce) {
          state.dotX = center;
          state.dotVelocity = 0;
        } else {
          var k = 360;
          var bounce = 0.3;
          var steps = Math.ceil(dt / (1 / 240));
          var h = dt / steps;
          for (var i = 0; i < steps; i++) {
            state.dotVelocity += (-k * (state.dotX - center) - 2 * (1 - 0.5 * bounce) * Math.sqrt(k) * state.dotVelocity) * h;
            state.dotX += state.dotVelocity * h;
          }
        }
        state.dotAlpha += (1 - state.dotAlpha) * (reduce ? 1 : 1 - Math.exp(-dt / 0.1));
        if (Math.abs(state.dotX - center) > 0.05 || Math.abs(state.dotVelocity) > 0.5 || state.dotAlpha < 0.999) {
          busy = true;
        }
      } else {
        state.dotAlpha += (0 - state.dotAlpha) * (reduce ? 1 : 1 - Math.exp(-dt / 0.1));
        if (state.dotAlpha > 0.002) busy = true;
        else state.dotAlpha = 0;
      }
      renderDot();
      if (busy) raf = requestAnimationFrame(tick);
    }

    function wake() {
      if (!raf) {
        last = 0;
        raf = requestAnimationFrame(tick);
      }
    }

    function evaluateCollapse() {
      var parent = root.parentElement;
      if (!parent || !measureEl || !measureList) return;
      var styles = getComputedStyle(parent);
      var available = parent.clientWidth - (parseFloat(styles.paddingLeft) || 0) - (parseFloat(styles.paddingRight) || 0);
      var listWidth = measureList.offsetWidth || 0;
      var height = readVar(root, '--pn-h');
      var pad = readVar(root, '--pn-pad');
      var gap = readVar(root, '--pn-gap');
      var logoWidth = logo ? (logo.offsetWidth || height) : 0;
      var need = (logoWidth ? logoWidth + gap : 0) + listWidth + pad * 2;
      var nextCollapsed = need > available + 0.5;
      root.toggleAttribute('data-collapsed', nextCollapsed);
      if (bar) bar.style.display = nextCollapsed ? 'none' : '';
      if (toggleBtn) toggleBtn.style.display = nextCollapsed ? '' : 'none';
      if (nextCollapsed) {
        closeAllSubmenus();
      } else {
        root.removeAttribute('data-open');
        if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'false');
        measure();
        wake();
      }
    }

    slots.forEach(function (slot, index) {
      var item = slot.querySelector('.pill-nav__item');
      var submenuId = item ? item.getAttribute('data-submenu') : null;

      bindPillSlotHover(slot, function (hovering) {
        state.hover = hovering ? index : -1;
        root.toggleAttribute('data-dot-lit', hovering && index === activeIndex);
        if (hovering) {
          if (submenuId) showSubmenu(submenuId, slot);
          else closeAllSubmenus();
        } else if (submenuId) {
          scheduleClose();
        }
      });

      if (item && submenuId) {
        item.addEventListener('click', function (event) {
          event.preventDefault();
          event.stopPropagation();
          toggleSubmenu(submenuId, slot);
        });
      }
    });

    submenus.forEach(function (panel) {
      panel.addEventListener('pointerenter', cancelCloseTimer);
      panel.addEventListener('pointerleave', scheduleClose);
      panel.querySelectorAll('a').forEach(function (link) {
        link.addEventListener('click', function () {
          closeAllSubmenus();
        });
      });
    });

    if (logoLink && mark) {
      logoLink.addEventListener('pointerenter', function (event) {
        if (event.pointerType === 'touch' || reduce || !mark.animate || mark.getAnimations().length) return;
        mark.animate([{ transform: 'scale(1)' }, { transform: 'scale(1.08)' }, { transform: 'scale(1)' }], {
          duration: 320,
          easing: 'cubic-bezier(0.22, 1, 0.36, 1)'
        });
      });
    }

    if (toggleBtn) {
      toggleBtn.addEventListener('click', function (event) {
        event.stopPropagation();
        var nextOpen = !root.hasAttribute('data-open');
        root.toggleAttribute('data-open', nextOpen);
        toggleBtn.setAttribute('aria-expanded', nextOpen ? 'true' : 'false');
      });
    }

    mobileSubTriggers.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var targetId = btn.getAttribute('data-mobile-submenu-target');
        var wrap = root.querySelector('[data-mobile-submenu-wrap="' + targetId + '"]');
        if (!wrap) return;
        var next = !wrap.classList.contains('is-open');
        wrap.classList.toggle('is-open', next);
        btn.setAttribute('aria-expanded', next ? 'true' : 'false');
      });
    });

    document.addEventListener('pointerdown', function (event) {
      var target = event.target;
      if (target && (root.contains(target) || target.closest('.cp-pill-submenu'))) return;
      closeAllSubmenus();
      root.removeAttribute('data-open');
      if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'false');
    });

    document.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape') return;
      closeAllSubmenus();
      root.removeAttribute('data-open');
      if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'false');
    });

    if (typeof ResizeObserver !== 'undefined') {
      new ResizeObserver(evaluateCollapse).observe(root.parentElement);
    } else {
      window.addEventListener('resize', evaluateCollapse);
    }

    evaluateCollapse();
    measure();
    wake();
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-pill-nav]').forEach(initPillNav);
  });
})();
