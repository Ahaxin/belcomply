/* Native details remain usable without JS. Add pointer/keyboard conveniences. */
(() => {
  const desktop = document.querySelector('.main-nav--primary');
  const mobile = document.querySelector('.mobile-menu--primary');
  if (!desktop || !mobile) return;
  const groups = [...desktop.querySelectorAll('.nav-group')];
  const mobileGroups = [...mobile.querySelectorAll('.mobile-nav-group')];
  const manual = new WeakSet();
  const desktopView = window.matchMedia('(min-width: 1091px)');

  function close(group) {
    group.open = false;
    manual.delete(group);
  }
  function closeOthers(group, peers) {
    peers.filter(peer => peer !== group).forEach(close);
  }

  groups.forEach(group => {
    const summary = group.querySelector('summary');
    group.addEventListener('pointerenter', event => {
      if (event.pointerType !== 'mouse' || !desktopView.matches) return;
      const focused = groups.find(peer => peer !== group && peer.open && peer.contains(document.activeElement));
      if (focused) return;
      closeOthers(group, groups);
      group.open = true;
    });
    group.addEventListener('pointerleave', event => {
      if (event.pointerType === 'mouse' && !manual.has(group) && !group.contains(document.activeElement)) close(group);
    });
    summary.addEventListener('click', event => {
      event.preventDefault();
      if (group.open && (manual.has(group) || event.detail === 0)) {
        close(group);
      } else {
        closeOthers(group, groups);
        group.open = true;
        manual.add(group);
      }
    });
    group.addEventListener('focusout', event => {
      if (event.relatedTarget && !group.contains(event.relatedTarget)) close(group);
    });
  });

  mobileGroups.forEach(group => group.addEventListener('toggle', () => {
    if (group.open) closeOthers(group, mobileGroups);
  }));
  mobile.addEventListener('toggle', () => {
    if (!mobile.open) mobileGroups.forEach(close);
  });
  document.addEventListener('pointerdown', event => {
    groups.filter(group => !group.contains(event.target)).forEach(close);
    if (!mobile.contains(event.target)) close(mobile);
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    const open = groups.find(group => group.open) ||
      (mobile.open && (mobileGroups.find(group => group.open && group.contains(document.activeElement)) || mobile));
    if (!open) return;
    event.preventDefault();
    close(open);
    open.querySelector('summary').focus();
  });
  desktopView.addEventListener('change', () => {
    groups.forEach(close);
    close(mobile);
  });
})();
