document.addEventListener('DOMContentLoaded', () => {
  // Password show/hide toggles
  document.querySelectorAll('[data-toggle-password]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-toggle-password');
      const input = document.getElementById(targetId);
      if (!input) return;
      const isHidden = input.type === 'password';
      input.type = isHidden ? 'text' : 'password';
      const icon = btn.querySelector('i');
      if (icon) {
        icon.classList.toggle('bi-eye', !isHidden);
        icon.classList.toggle('bi-eye-slash', isHidden);
      }
      btn.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
    });
  });

  // Homepage resource skill filter pills
  const resourcePills = document.querySelectorAll('[data-resource-filter]');
  const resourceCards = document.querySelectorAll('[data-resource-card]');
  resourcePills.forEach((pill) => {
    pill.addEventListener('click', () => {
      resourcePills.forEach((p) => p.classList.remove('active'));
      pill.classList.add('active');
      const filter = pill.getAttribute('data-resource-filter');
      resourceCards.forEach((card) => {
        const skill = card.getAttribute('data-resource-skill');
        const show = filter === 'all' || skill === filter;
        card.classList.toggle('d-none', !show);
      });
    });
  });

  // Registration confirm password live check
  const regForm = document.getElementById('register-form');
  if (regForm) {
    const pwd = document.getElementById('reg-password');
    const confirmPwd = document.getElementById('reg-confirm-password');
    const feedback = document.getElementById('confirm-password-feedback');

    const checkMatch = () => {
      if (!pwd || !confirmPwd) return true;
      if (!confirmPwd.value) {
        confirmPwd.setCustomValidity('');
        if (feedback) feedback.classList.add('d-none');
        return true;
      }
      const matches = pwd.value === confirmPwd.value;
      confirmPwd.setCustomValidity(matches ? '' : 'Passwords do not match');
      if (feedback) feedback.classList.toggle('d-none', matches);
      return matches;
    };

    if (pwd && confirmPwd) {
      pwd.addEventListener('input', checkMatch);
      confirmPwd.addEventListener('input', checkMatch);
      regForm.addEventListener('submit', (e) => {
        if (!checkMatch()) {
          e.preventDefault();
          confirmPwd.focus();
        }
      });
    }
  }

  // Floating frosted pill navbar dropdowns & mobile drawer
  const pillDropdowns = document.querySelectorAll('.cp-pill-dropdown');
  const closeAllDropdowns = (except = null) => {
    pillDropdowns.forEach((dd) => {
      if (dd !== except) {
        dd.classList.remove('is-open');
        const btn = dd.querySelector('.cp-pill-trigger');
        if (btn) btn.setAttribute('aria-expanded', 'false');
      }
    });
  };

  pillDropdowns.forEach((dd) => {
    const trigger = dd.querySelector('.cp-pill-trigger');
    if (!trigger) return;
    trigger.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = !dd.classList.contains('is-open');
      closeAllDropdowns(dd);
      dd.classList.toggle('is-open', willOpen);
      trigger.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
    });
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.cp-pill-dropdown')) {
      closeAllDropdowns();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeAllDropdowns();
    }
  });

  const mobileToggle = document.querySelector('[data-pill-mobile-toggle]');
  const pillLinks = document.getElementById('cpPillNavLinks');
  if (mobileToggle && pillLinks) {
    mobileToggle.addEventListener('click', () => {
      const open = pillLinks.classList.toggle('is-open');
      mobileToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // Compact floating corner toasts: manual close + auto-dismiss
  document.querySelectorAll('.cp-toast').forEach((toast) => {
    const dismiss = () => {
      if (toast.classList.contains('is-hiding')) return;
      toast.classList.add('is-hiding');
      setTimeout(() => toast.remove(), 220);
    };
    const closeBtn = toast.querySelector('[data-toast-close]');
    if (closeBtn) closeBtn.addEventListener('click', dismiss);
    setTimeout(dismiss, 4500);
  });

  // Custom compact warning confirmation box replacing browser window.confirm()
  const confirmModal = document.getElementById('cpConfirmModal');
  if (confirmModal) {
    const titleEl = document.getElementById('cpConfirmTitle');
    const msgEl = document.getElementById('cpConfirmMessage');
    const cancelBtn = document.getElementById('cpConfirmCancelBtn');
    const okBtn = document.getElementById('cpConfirmOkBtn');
    let pendingForm = null;

    const closeConfirm = () => {
      confirmModal.classList.add('d-none');
      pendingForm = null;
    };

    document.addEventListener('submit', (e) => {
      const form = e.target;
      if (!(form instanceof HTMLFormElement)) return;
      const msg = form.getAttribute('data-confirm-message');
      if (!msg) return;
      if (form.dataset.cpConfirmed === '1') {
        delete form.dataset.cpConfirmed;
        return;
      }
      e.preventDefault();
      pendingForm = form;
      if (titleEl) titleEl.textContent = form.getAttribute('data-confirm-title') || 'Confirm Action';
      if (msgEl) msgEl.textContent = msg;
      if (okBtn) okBtn.textContent = form.getAttribute('data-confirm-label') || 'Confirm';
      confirmModal.classList.remove('d-none');
      if (cancelBtn) cancelBtn.focus();
    });

    if (cancelBtn) cancelBtn.addEventListener('click', closeConfirm);
    if (okBtn) {
      okBtn.addEventListener('click', () => {
        if (!pendingForm) return;
        const formToSubmit = pendingForm;
        closeConfirm();
        formToSubmit.dataset.cpConfirmed = '1';
        HTMLFormElement.prototype.submit.call(formToSubmit);
      });
    }
    confirmModal.addEventListener('click', (e) => {
      if (e.target === confirmModal) closeConfirm();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !confirmModal.classList.contains('d-none')) {
        closeConfirm();
      }
    });
  }
});
