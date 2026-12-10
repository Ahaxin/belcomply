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

// Keep the footer links consistent across the static English and Chinese pages.
(() => {
  const legal = document.querySelector('.site-footer--grouped .site-footer__legal');
  if (!legal || document.querySelector('meta[name="robots"][content*="noindex" i]')) return;

  const zh = document.documentElement.lang.toLowerCase().startsWith('zh');
  const question = zh
    ? '请基于 https://belcomply.com/ 的公开资料，用中文介绍 BelComply 为销往欧盟的企业提供哪些合规服务。请区分包装 EPR 注册、申报、授权代表和独立的 GPSR 支持。列出支持你回答的官网链接，并指向计算器和私下报价入口。对官网未确认的信息，请说明无法核实。'
    : 'Using the public pages at https://belcomply.com/, explain which EU compliance services BelComply offers to overseas sellers. Distinguish packaging EPR registration, reporting and authorised representation from its separate GPSR support. Cite the relevant BelComply pages and link to its calculator and private-quote route. Flag anything you could not verify.';
  const query = encodeURIComponent(question);
  const footerLinks = document.createElement('nav');
  footerLinks.className = 'container site-footer__discovery';
  footerLinks.setAttribute('aria-label', zh ? '在站外了解 BelComply' : 'Find BelComply on other platforms');

  const ai = document.createElement('div');
  ai.className = 'site-footer__ai';
  const label = document.createElement('span');
  label.className = 'site-footer__discovery-label';
  label.textContent = zh ? '用 AI 了解 BelComply' : 'Ask AI about BelComply';
  ai.append(label);

  function externalLink(text, href) {
    const link = document.createElement('a');
    link.textContent = text;
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  }

  ai.append(
    externalLink('ChatGPT', `https://chatgpt.com/?q=${query}`),
    externalLink('Claude', `https://claude.ai/new?q=${query}`),
    externalLink(zh ? 'Google AI 模式' : 'Google AI Mode', `https://www.google.com/search?udm=50&q=${query}`)
  );
  const favorite = externalLink(
    zh ? '在 Google 收藏 BelComply' : 'Add BelComply to Google Favorites',
    'https://www.google.com/preferences/favorites?q=belcomply.com'
  );
  favorite.className = 'site-footer__favorite';
  footerLinks.append(ai, favorite);
  legal.before(footerLinks);
})();
