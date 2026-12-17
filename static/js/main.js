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
});
