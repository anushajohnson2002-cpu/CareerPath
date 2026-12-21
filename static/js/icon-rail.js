(function () {
  function initIconRail() {
    var rail = document.getElementById('cpIconRail');
    var mobileToggle = document.getElementById('cpRailMobileToggle');
    var backdrop = document.getElementById('cpRailBackdrop');
    if (!rail) return;

    rail.addEventListener('mouseenter', function () {
      document.body.classList.add('cp-rail-expanded');
    });
    rail.addEventListener('mouseleave', function () {
      document.body.classList.remove('cp-rail-expanded');
    });

    function setDrawerOpen(open) {
      rail.classList.toggle('is-open', open);
      if (backdrop) backdrop.classList.toggle('is-open', open);
      if (mobileToggle) mobileToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    if (mobileToggle) {
      mobileToggle.addEventListener('click', function () {
        setDrawerOpen(!rail.classList.contains('is-open'));
      });
    }

    if (backdrop) {
      backdrop.addEventListener('click', function () {
        setDrawerOpen(false);
      });
    }

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && rail.classList.contains('is-open')) {
        setDrawerOpen(false);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', initIconRail);
})();
