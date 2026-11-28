"""Render the shared bilingual header; all destination links are static HTML."""

import argparse
from html import escape
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
HEADER = re.compile(r'<header class="site-header">.*?</header>', re.S)
ASSETS = ('<link rel="stylesheet" href="/assets/css/site-navigation.css">'
          '<script src="/assets/js/site-navigation.js" defer></script>')


def render_header(lang, current, alternate):
    zh = lang == 'zh'
    home = '/zh/' if zh else '/'

    def label(en, cn):
        return cn if zh else en

    def path(slug):
        if slug == 'epr-compliance-for-us-companies' and not zh:
            return '/' + slug
        return f'/{lang}/{slug}'

    def link(slug, en, cn, *, section=False, css=''):
        href = path(slug)
        exact = current == href
        classes = ' '.join(x for x in (css, 'nav-current' if section or exact else '') if x)
        attrs = f' class="{classes}"' if classes else ''
        attrs += ' aria-current="page"' if exact else ''
        return f'<a href="{href}"{attrs}>{escape(label(en, cn))}</a>'

    slug = current.rstrip('/').rsplit('/', 1)[-1].removesuffix('.html')
    packaging = [
        ('packaging-epr', 'EU packaging EPR', '欧盟包装EPR'),
        ('belgium-epr', 'Belgium packaging EPR', '比利时包装EPR'),
        ('belgium-epr-authorised-representative', 'Belgium EPR authorised representative', '比利时EPR授权代表'),
        ('belgium-packaging-epr-cost', 'Belgium EPR cost calculator', '比利时EPR费用计算器'),
        ('epr-assessment', 'Free initial EPR assessment', '免费EPR初步评估'),
    ]
    other = [
        ('weee-compliance', 'WEEE (electronics)', 'WEEE电子电器合规'),
        ('battery-epr', 'Battery EPR', '电池EPR'),
        ('gpsr', 'GPSR (product safety)', 'GPSR产品安全'),
        ('services', 'All services', '全部服务'),
    ]
    sellers = [
        ('epr-compliance-for-us-companies', 'US companies', '美国企业'),
        ('uk-sellers', 'UK sellers', '英国卖家'),
        ('china-sellers', 'China sellers', '中国卖家'),
    ]

    def nav(mobile=False):
        def group(en, cn, items):
            active = ' nav-current' if slug in {item[0] for item in items} else ''
            name = 'mobile-nav-group' if mobile else 'nav-group'
            return (f'<details class="{name}{active}"><summary>{escape(label(en, cn))}</summary>'
                    '<div class="nav-menu">' + ''.join(link(*item) for item in items) + '</div></details>')

        content = (group('Packaging EPR', '包装EPR', packaging)
                   + link('coverage', 'EU Countries', '欧盟各国', section=slug.endswith('-packaging-epr'))
                   + group('Other Services', '其他服务', other)
                   + group('For Sellers', '跨境卖家', sellers)
                   + link('blog', 'Guides', '合规指南', section=slug.startswith('post-')))
        if mobile:
            content += link('contact', 'Get a quote', '获取报价', css='mobile-nav-contact')
        return content

    return (
        '<header class="site-header"><div class="site-header__inner site-header__inner--primary">'
        f'<a class="brand" href="{home}"><span class="brand__text">'
        '<span class="brand__name"><span class="brand__bel">Bel</span><span class="brand__comply">Comply</span></span>'
        '<span class="brand__tag">EU COMPLIANCE · EUROPE-WIDE</span></span></a>'
        f'<nav class="main-nav main-nav--primary" aria-label="{label("Main navigation", "主导航")}">{nav()}</nav>'
        '<div class="header-actions">'
        f'<details class="mobile-menu mobile-menu--primary"><summary><span class="menu-icon" aria-hidden="true"></span>{label("Menu", "菜单")}</summary>'
        f'<nav aria-label="{label("Mobile navigation", "移动端导航")}">{nav(True)}</nav></details>'
        f'<a class="lang-switch" href="{escape(alternate, quote=True)}" lang="{label("zh-CN", "en")}">{label("中文", "EN")}</a>'
        + link('contact', 'Get a quote', '获取报价', css='btn btn--gold btn--sm nav-quote')
        + '</div></div></header>'
    )


def update_document(source, file):
    lang = 'zh' if file.parts[0] == 'zh' else 'en'
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', source)
    if canonical:
        current = urlsplit(canonical[1]).path
        hreflang = 'en' if lang == 'zh' else 'zh-CN'
        alternate = re.search(rf'<link rel="alternate" hreflang="{hreflang}" href="([^"]+)"', source)
        if not alternate:
            raise ValueError(f'Missing alternate language: {file}')
        alternate = urlsplit(alternate[1]).path
    elif file.name == 'thank-you.html':
        current = f'/{lang}/thank-you.html'
        alternate = ('/en/' if lang == 'zh' else '/zh/') + 'thank-you.html'
    else:
        raise ValueError(f'Missing canonical: {file}')

    replacement = render_header(lang, current, alternate)
    result, count = HEADER.subn(lambda _: replacement, source)
    if count != 1:
        raise ValueError(f'Expected one header: {file} ({count})')
    if ASSETS not in result:
        result = result.replace('</head>', ASSETS + '</head>', 1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='update every shared-header page')
    args = parser.parse_args()
    files = [ROOT/'index.html', ROOT/'epr-compliance-for-us-companies.html',
             *sorted((ROOT/'en').glob('*.html')), *sorted((ROOT/'zh').glob('*.html'))]
    changed = []
    for file in files:
        source = file.read_text(encoding='utf-8')
        if not HEADER.search(source):
            continue
        rendered = update_document(source, file.relative_to(ROOT))
        if source != rendered:
            changed.append(str(file.relative_to(ROOT)))
            if args.write:
                file.write_text(rendered, encoding='utf-8', newline='\n')
    print(f'{len(files)} candidates; {len(changed)} {"updated" if args.write else "would change"}')
    if not args.write and changed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
