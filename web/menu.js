'use strict';
// The hamburger menu below 60rem. The panel's look and animation are in style.css; this only holds the open state.
(function () {
  const rail = document.querySelector('.rail'), toggle = document.getElementById('menu-toggle');
  if (!rail || !toggle) return;
  const wide = matchMedia('(min-width: 60rem)');
  function set(open) { rail.toggleAttribute('data-open', open); toggle.setAttribute('aria-expanded', String(open)); }
  toggle.onclick = () => set(!rail.hasAttribute('data-open'));
  // Choosing a reading time or a news type is the point of opening the menu, so close it to show the result.
  rail.addEventListener('click', (e) => { if (e.target.closest('[data-min],[data-tier]')) set(false); });
  document.addEventListener('click', (e) => { if (!rail.contains(e.target)) set(false); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && rail.hasAttribute('data-open')) { set(false); toggle.focus(); } });
  wide.addEventListener('change', () => set(false));
}());
