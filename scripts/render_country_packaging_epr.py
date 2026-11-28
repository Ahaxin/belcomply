"""Render reviewed, bilingual country service pages and their discovery links.

The facts and copy live in country_packaging_epr.json. This is a static build,
not a runtime data source or an automated legal-content publication system.
Run from a reviewed working tree; it deliberately preserves existing URLs.
"""

import argparse
from datetime import date
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(__file__).with_name("country_packaging_epr.json")
EXPANSIONS = tuple(DATA.with_name(f"country_packaging_epr_{batch}.json") for batch in ("a2","a3","a4"))
BASE = "https://belcomply.com"
LANGS = {"en": "en", "zh": "zh-CN"}
ORG = {"@type": "Organization", "@id": BASE + "/#organization", "name": "BelComply",
       "url": BASE + "/", "email": "info@belcomply.com", "vatID": "BE1043925777",
       "address": {"@type": "PostalAddress", "addressCountry": "BE"},
       "logo": BASE + "/assets/logo.svg"}
REGULATION = "https://eur-lex.europa.eu/eli/reg/2025/40/oj"
EU_REGISTER_SUMMARY = "https://green-forum.ec.europa.eu/green-business/packaging-and-packaging-waste-regulation-implementation/extended-producer-responsibility-obligations-eu-member-states-and-eea-countries-packaging-waste_en"
RELATED = {
    "DE": ["AT","NL","PL","CZ"], "FR":["LU","ES","IT","DE"],
    "NL":["DE","LU","DK","FR"], "IT":["AT","SI","FR","ES"], "ES":["PT","FR","IT","IE"],
    "PL":["DE","CZ","SK","LT"],"AT":["DE","CZ","SK","IT"],"IE":["FR","NL","ES","PT"],
    "SE":["DK","FI","EE","DE"],"DK":["SE","DE","NL","FI"],"FI":["SE","EE","LV","DK"],
    "PT":["ES","FR","IT","IE"],"CZ":["SK","DE","PL","AT"],"SK":["CZ","AT","HU","PL"],
    "HU":["AT","SK","RO","HR"],"RO":["HU","BG","GR","PL"],"GR":["CY","BG","RO","IT"],
    "HR":["SI","HU","AT","IT"],"SI":["HR","IT","AT","HU"],
    "BG":["RO","GR","HU","CY"],"EE":["LV","LT","FI","SE"],"LV":["EE","LT","PL","FI"],
    "LT":["LV","EE","PL","SE"],"LU":["FR","DE","NL","AT"],"MT":["IT","CY","GR","ES"],"CY":["GR","MT","BG","IT"],
}


def load_data():
    """Keep authored A1 and the independently reviewed expansion records in order."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    for file in EXPANSIONS:
        if not file.exists():
            continue
        batch = json.loads(file.read_text(encoding="utf-8"))
        for c in batch["countries"]:
            c["reviewed"] = batch["reviewed"]
            c["batch"] = batch["batch"]
            c["sources"] = [dict(zip(("id","url","en","zh"), source)) for source in c["sources"]]
            if c.get("eu_summary", True):
                c["sources"].append({"id":"eu-country-summary","url":EU_REGISTER_SUMMARY,
                                     "en":"European Commission — country information supplied by national authorities (including pre-PPWR context)",
                                     "zh":"欧盟委员会：各国主管机构提交的包装EPR概要（含PPWR以前的情况）"})
            for lang in LANGS:
                d = c[lang]
                d["name"] = c["names"][lang]
                d["answer_title"], d["answer"] = d.pop("qa")
                d["facts_heading"] = f"{d['name']} packaging EPR at a glance" if lang=="en" else f"{d['name']}包装EPR速览"
                d["facts_caption"] = "Country-specific documents and responsibilities to check." if lang=="en" else "按国家核对登记、体系、申报、代表及凭证。"
                d["scope_heading"] = f"How BelComply supports {d['name']} packaging EPR" if lang=="en" else f"BelComply如何协助{d['name']}包装EPR？"
                d["faq_heading"] = f"{d['name']} packaging EPR questions" if lang=="en" else f"{d['name']}包装EPR常见问题"
                d["final_heading"] = f"Prepare your {d['name']} packaging EPR assessment." if lang=="en" else f"准备{d['name']}包装EPR需求。"
                d["sections"] = [{"id": section[0], "heading": section[1], "paragraphs": section[2:]} for section in d["sections"]]
                d["guide"] = (["post-eu-producer-register","EU producer register guide"] if lang=="en" else ["post-eu-producer-register","欧盟生产者登记指南"])
            data["countries"].append(c)
    return data


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def write(path, text):
    file = ROOT / path
    if not file.exists() or file.read_text(encoding="utf-8") != text:
        file.write_text(text, encoding="utf-8", newline="\n")
        return True
    return False


def require_once(text, old, new, label):
    if text.count(old) != 1:
        raise ValueError(f"{label}: expected exactly one anchor, found {text.count(old)}")
    return text.replace(old, new, 1)


def path_for(country, lang):
    return f"/{lang}/{country['slug']}"


def lang_text(lang, en, zh):
    return en if lang == "en" else zh


def a(href, label):
    return f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'


def official_source_links(country, lang):
    links = [f'<li id="source-{escape(s["id"])}">{a(s["url"], s[lang])}</li>' for s in country["sources"]]
    links.append(f'<li>{a(REGULATION, lang_text(lang, "EU Packaging and Packaging Waste Regulation — Regulation (EU) 2025/40", "欧盟包装及包装废弃物法规 — (EU) 2025/40"))}</li>')
    return "<ul>" + "\n".join(links) + "</ul>"


def shell(lang, alternate):
    base = read(f"{lang}/packaging-epr.html")
    header = re.search(r'<header class="site-header">.*?</header>', base, re.S).group()
    footer = re.search(r'<footer class="site-footer site-footer--grouped">.*?</footer>', base, re.S).group()
    other = "zh" if lang == "en" else "en"
    header = require_once(header, f'class="lang-switch" href="/{other}/packaging-epr"',
                          f'class="lang-switch" href="{alternate}"', f"{lang} header")
    return header, footer


def country_nav(countries, lang, current=None, compact=False):
    choices = [{"slug": "belgium-epr", "en": "Belgium", "zh": "比利时"}]
    if current:
        cur = next(c for c in countries if c["slug"] == current)
        nearby = RELATED.get(cur["code"], [])
        selected = [c for code in nearby for c in countries if c["code"]==code]
    elif compact:
        selected = countries[:5]
    else:
        selected = countries
    choices.extend({"slug": c["slug"], "en": c["en"]["name"], "zh": c["zh"]["name"]} for c in selected)
    links = [a(path_for(c, lang), f'{c[lang]} {"packaging EPR" if lang == "en" else "包装EPR"}')
             for c in choices if c["slug"] != current]
    if compact and not current and len(countries)>len(selected):
        links.append(a(f"/{lang}/coverage#country-packaging-services",lang_text(lang,"All EU destination pages","全部欧盟国别服务")))
    return " · ".join(links) if compact else '<ul class="country-list">' + "".join(f"<li>{link}</li>" for link in links) + "</ul>"


def render(country, lang, countries):
    d = country[lang]
    url = BASE + path_for(country, lang)
    en_url, zh_url = (BASE + path_for(country, loc) for loc in LANGS)
    alternate = path_for(country, "zh" if lang == "en" else "en")
    title, description, h1 = (escape(d[key], quote=True) for key in ("title", "description", "h1"))
    contact = f'/{lang}/contact?country={country["code"]}&service=packaging-epr'
    home = "/" if lang == "en" else "/zh/"
    us = "/epr-compliance-for-us-companies" if lang == "en" else "/zh/epr-compliance-for-us-companies"
    label = lambda en, zh: lang_text(lang, en, zh)
    service_id = url + "#service"
    graph = {"@context": "https://schema.org", "@graph": [ORG,
        {"@type": "WebPage", "@id": url+"#webpage", "url": url,
         "name": d["title"], "description": d["description"], "inLanguage": LANGS[lang],
         "about": {"@id": service_id}, "dateModified": country["reviewed"]},
        {"@type": "Service", "@id": service_id, "name": d["h1"],
         "description": d["lead"], "provider": {"@id": ORG["@id"]},
         "areaServed": {"@type": "Country", "name": country["en"]["name"]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": label("Home", "首页"), "item": BASE + home},
            {"@type": "ListItem", "position": 2, "name": label("EU coverage", "欧盟覆盖"), "item": BASE + f"/{lang}/coverage"},
            {"@type": "ListItem", "position": 3, "name": d["h1"], "item": url}]}]}
    schema = json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    head = f'''<!DOCTYPE html>
<html lang="{LANGS[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{description}"><meta name="robots" content="index,follow">
<link rel="canonical" href="{url}"><link rel="alternate" hreflang="en" href="{en_url}"><link rel="alternate" hreflang="zh-CN" href="{zh_url}"><link rel="alternate" hreflang="x-default" href="{en_url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="BelComply"><meta property="og:title" content="{title}"><meta property="og:description" content="{description}"><meta property="og:url" content="{url}"><meta property="og:locale" content="{label('en_US','zh_CN')}"><meta property="og:locale:alternate" content="{label('zh_CN','en_US')}">
<meta property="og:image" content="{BASE}/logo.png"><meta property="og:image:alt" content="BelComply"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{description}"><meta name="twitter:image" content="{BASE}/logo.png">
<link rel="icon" type="image/png" href="/logo.png"><link rel="stylesheet" href="/assets/css/site.css"><script type="application/ld+json">{schema}</script></head><body>'''
    header, footer = shell(lang, alternate)
    fact_rows = "\n".join(f'<tr><th scope="row">{escape(k)}</th><td>{v}</td></tr>' for k, v in d["facts"])
    sections = "\n".join(f'<h2 id="{escape(section["id"])}">{escape(section["heading"])}</h2>\n' +
                         "\n".join(f"<p>{p}</p>" for p in section["paragraphs"])
                         for section in d["sections"])
    faq = "\n".join(f'<details><summary>{escape(q)}</summary><p>{answer}</p></details>' for q, answer in d["faq"])
    guide_href = f'/{lang}/{d["guide"][0]}'
    service_scope = label(
        "The free initial assessment identifies requirements and the documents still needed. Any implementation, reporting work or formal EPR representation is agreed separately in a written quotation and, where required, under an appropriate mandate. BelComply is based in Belgium and supports EU-wide engagements; a quotation is not itself an appointment or proof of registration.",
        "免费初步评估用于明确适用义务及仍需补充的资料。具体办理、申报和正式EPR授权代表服务另行书面报价，并按适用规则签订委托文件。BelComply立足比利时，支持全欧盟业务；报价本身不构成正式授权或注册证明。")
    cta_text = label(f"Get an EPR quote for {d['name']}", f"咨询{d['name']}包装EPR")
    reviewed = label("Official sources reviewed 28 November 2026", "官方资料复核日期：2026年11月28日") if country["reviewed"] == "2026-11-28" else label(f"Official sources reviewed {country['reviewed']}", f"官方资料复核日期：{country['reviewed']}")
    legal_scope = label("General compliance information, not an official registration or a legal determination for your business. Confirm the current country rules and your actual sales route before acting.", "本页提供一般合规信息，不代表官方注册或针对企业的法律结论；办理前应确认该国现行规则和实际销售路径。")
    market_nav = country_nav(countries, lang, current=country["slug"], compact=True)
    main = f'''<main>
<section class="section section--warm"><div class="container reading">
<nav class="small" aria-label="{label('Breadcrumb','面包屑导航')}">{a(home,label('Home','首页'))} / {a(f'/{lang}/coverage',label('EU coverage','欧盟覆盖'))} / {escape(d['name'])}</nav>
<div class="eyebrow">{escape(country['en']['name'].upper())} / PACKAGING EPR</div><h1>{h1}</h1>
<p class="lead">{escape(d['lead'])}</p>
<div class="cta-line"><a class="btn btn--gold" href="{escape(contact,quote=True)}">{escape(cta_text)} →</a><a class="btn btn--outline-dark" href="/{lang}/epr-assessment">{label('Free initial assessment','免费初步评估')}</a></div>
<div class="answer-box" style="margin-top:24px"><b>{escape(d['answer_title'])}</b><p>{d['answer']}</p></div>
<p class="small">{reviewed} · {label('Packaging EPR, not GPSR','仅包装EPR，GPSR另行评估')}</p></div></section>
<section class="section"><div class="container reading">
<h2 id="at-a-glance">{escape(d['facts_heading'])}</h2><div class="table-wrap"><table class="service-table"><caption>{escape(d['facts_caption'])}</caption><thead><tr><th scope="col">{label('Requirement','事项')}</th><th scope="col">{label('What to check','需要核对')}</th></tr></thead><tbody>{fact_rows}</tbody></table></div>
{sections}
<h2 id="service-scope">{escape(d['scope_heading'])}</h2><p>{escape(service_scope)}</p><p>{label('Our','我们的')} {a(f'/{lang}/packaging-epr',label('EU packaging EPR service','欧盟包装EPR服务'))}{label(' covers coordinated country-level assessment. For product-related streams and safety,', '可按目的国协调评估。对于产品类EPR及安全责任，')} {a(f'/{lang}/weee-compliance',label('WEEE','WEEE'))}, {a(f'/{lang}/battery-epr',label('battery EPR','电池EPR'))} {label('and','与')} {a(f'/{lang}/gpsr','GPSR')} {label('are separately scoped; a packaging mandate does not cover them.','均需单独确认，包装授权不会自动覆盖这些义务。')}</p>
<h2 id="questions">{escape(d['faq_heading'])}</h2><div class="question-list">{faq}</div>
<h2 id="sources">{label('Official sources and further reading','官方资料与延伸阅读')}</h2><div class="source-links"><p>{reviewed}. {legal_scope}</p>{official_source_links(country,lang)}</div>
<h2>{label('Selling into more than one EU country?','同时向多个欧盟国家销售？')}</h2><p>{label('Prepare the correct producer records for each country. See','应为不同目的国分别准备生产者资料。查看')} {a(us,label('EU EPR for US companies','美国企业欧盟EPR'))} · {a(f'/{lang}/uk-sellers',label('EU EPR for UK sellers','英国企业欧盟EPR'))} · {a(guide_href,d['guide'][1])} · {a(f'/{lang}/post-epr-registration-numbers',label('EPR registration number guide','EPR注册号指南'))}.</p><p>{market_nav}</p><p>{a(f'/{lang}/coverage#country-packaging-services',label('All EU country coverage and country service pages →','查看欧盟全部国家覆盖与逐国服务 →'))}</p>
</div></section><section class="section section--navy"><div class="container"><div class="eyebrow" style="color:#e3cb95">{label('YOUR NEXT STEP','下一步')}</div><h2 style="color:white">{escape(d['final_heading'])}</h2><p style="color:#c0cbd9">{escape(d['final_copy'])}</p><a class="btn btn--gold" href="{escape(contact,quote=True)}">{escape(cta_text)} →</a></div></section></main>'''
    return "\n".join((head, header, main, footer, "</body></html>\n"))


def insert_block(text, key, anchor, block, label):
    start, end = f"<!-- {key}:start -->", f"<!-- {key}:end -->"
    combined = f"{start}{block}{end}"
    if start in text:
        return re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _: combined, text, count=1, flags=re.S)
    return require_once(text, anchor, combined + anchor, label)


def update_navigation(data):
    countries = data["countries"]
    changed = []
    for lang in LANGS:
        label = lambda en, zh: lang_text(lang, en, zh)
        coverage = f"{lang}/coverage.html"
        text = read(coverage)
        items = [{"slug": "belgium-epr", "code": "BE", "en": {"name": "Belgium", "coverage": "Fost Plus, Valipac and EPRiBEL registration routes; household and professional packaging assessed separately."}, "zh": {"name": "比利时", "coverage": "Fost Plus、Valipac及EPRiBEL注册路径；家庭与工商业包装分别评估。"}}, *countries]
        for country in items:
            c = country[lang]
            pattern = rf'(<details class="coverage-flag"><summary><span class="coverage-flag__icon"><img src="/assets/flags/{country["code"].lower()}\.svg".*?<div class="coverage-flag__info">).*?(</div></details>)'
            name = c["name"]
            heading = label(f"Coverage in {name}", f"{name}服务范围")
            info = f'<h3>{escape(heading)}</h3><p>{escape(c["coverage"])}</p>{a(path_for(country,lang),label("Packaging EPR service details →","查看包装EPR服务 →"))}'
            text, n = re.subn(pattern, lambda m: m[1] + info + m[2], text, count=1, flags=re.S)
            if n != 1:
                raise ValueError(f"{coverage}: missing flag {country['code']}")
        block = f'<h2 id="country-packaging-services">{label("Packaging EPR services by country","各国包装EPR服务")}</h2><p>{label("Open your destination’s service page for its registration route, representation assessment, reporting documentation and quote. Each market is assessed separately.","点击目的国，了解各国登记路径、授权代表评估、申报材料与报价。按目的国分别确认义务。")}</p>{country_nav(countries,lang)}'
        anchor = label('<h2>Country coverage and registration are different</h2>','<h2>服务覆盖与注册范围需要区分</h2>')
        text = insert_block(text,"country-packaging-links",anchor,block,coverage)
        write(coverage,text)
        changed.append(coverage)

        # These are contextual links, not a rewrite of the existing guides.
        links = country_nav(countries,lang,compact=True)
        pblock = f'<p id="country-service-links"><strong>{label("Explore packaging EPR by destination:","按目的国了解包装EPR：")}</strong> {links}.</p>'
        updates = [
            (f"{lang}/packaging-epr.html",label('<h2>Does a packaging mandate include WEEE, batteries or GPSR?</h2>','<h2>包装代理是否包含 WEEE、电池或 GPSR？</h2>'),pblock),
            (f"{lang}/uk-sellers.html",label('<h2>What can BelComply scope for your UK business?</h2>','<h2>BelComply可以为英国企业确认哪些服务范围？</h2>'),pblock),
            ("epr-compliance-for-us-companies.html" if lang == "en" else "zh/epr-compliance-for-us-companies.html",label('<h2>PPWR representation and GPSR are separate</h2>','<h2>区分PPWR代表与GPSR业务</h2>'),pblock),
            (f"{lang}/belgium-epr.html",label('<h2>What to prepare</h2>','<h2>需要准备哪些资料</h2>'),f'<p>{label("Selling beyond Belgium? See our","销售至其他欧盟国家？查看") } {a(f"/{lang}/coverage#country-packaging-services",label("country-specific packaging EPR services","各国包装EPR服务及注册路径"))}.</p>'),
            (f"{lang}/post-eu-producer-register.html",label('<h2 id="belgium-route">Belgium: what if I have a Fost Plus or Valipac membership but no producer-register number?</h2>','<h2 id="belgium-route">比利时：已有Fost Plus或Valipac会员，尚无生产者注册号怎么办？</h2>'),pblock),
        ]
        for file, anchor, block in updates:
            text = read(file)
            # Resolve the exact established heading when needed, never a broad text rewrite.
            if text.count(anchor) != 1:
                raise ValueError(f"{file}: inspect the current insertion heading: {anchor}")
            new = insert_block(text,"country-packaging-links",anchor,block,file)
            if "post-eu-producer-register" in file:
                new = re.sub(r'"dateModified"\s*:\s*"\d{4}-\d{2}-\d{2}"', f'"dateModified": "{data["modified"]}"', new, count=1)
                new = re.sub(r'<p class="eyebrow">(?:Updated|更新于).*?</p>',lambda _: '<p class="eyebrow">'+label('Updated 28 November 2026 · country service links added; register evidence reviewed 21 November 2026','更新于2026年11月28日 · 增加国别服务链接；登记证据复核于2026年11月21日')+'</p>',new,count=1)
            write(file,new)
            changed.append(file)

        # Only a harmless opt-in message prefill: the existing form action, fields and send flow remain intact.
        contact = f"{lang}/contact.html"
        text = read(contact)
        script = '<script src="/assets/js/country-enquiry.js" defer></script>'
        if script not in text:
            write(contact,require_once(text,"</head>",script+"</head>",contact))
        changed.append(contact)
    return changed


def canonical_of_file(file):
    return re.search(r'<link rel="canonical" href="([^"]+)"',read(file)).group(1)


def update_discovery(data, nav_files):
    countries = data["countries"]
    sitemap = read("sitemap.xml")
    modified = data["modified"]
    for url in [canonical_of_file(p) for p in nav_files]:
        pattern = r'(<url>\s*<loc>'+re.escape(url)+r'</loc>\s*<lastmod>)[^<]+(</lastmod>)'
        sitemap, n = re.subn(pattern,lambda m:m[1]+modified+m[2],sitemap,count=1)
        if n != 1:
            raise ValueError(f"sitemap missing existing URL: {url}")
    redirects = read("_redirects").rstrip() + "\n"
    for country in countries:
        en, zh = (BASE+path_for(country,l) for l in LANGS)
        for lang in LANGS:
            url = BASE+path_for(country,lang)
            if f"<loc>{url}</loc>" not in sitemap:
                entry = f'''  <url>\n    <loc>{url}</loc>\n    <lastmod>{country['reviewed']}</lastmod>\n    <xhtml:link rel="alternate" hreflang="en" href="{en}" />\n    <xhtml:link rel="alternate" hreflang="zh-CN" href="{zh}" />\n    <xhtml:link rel="alternate" hreflang="x-default" href="{en}" />\n  </url>\n'''
                sitemap = require_once(sitemap,"</urlset>",entry+"</urlset>","sitemap")
            rule = f"{path_for(country,lang)}.html {url} 301"
            if rule not in redirects.splitlines(): redirects += rule + "\n"
    write("sitemap.xml",sitemap)
    write("_redirects",redirects)
    llms = read("llms.txt")
    lines = ["## Packaging EPR services by destination", "Country-specific information and service scoping; registration and any formal mandate must match the actual country, producer and packaging stream."]
    for country in countries:
        for lang in LANGS:
            lines.append(f'- [{country[lang]["h1"]}]({BASE+path_for(country,lang)})')
    block = "\n".join(lines) + "\n\n"
    llms = re.sub(r'## Packaging EPR services by destination\n.*?(?=^## |\Z)',"",llms,flags=re.S|re.M)
    llms = require_once(llms,"## Marketplace verification guides",block+"## Marketplace verification guides","llms.txt")
    write("llms.txt",llms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="render after explicit review of source data")
    args = parser.parse_args()
    if not args.write:
        parser.error("use --write to explicitly render reviewed content")
    data = load_data()
    assert date.fromisoformat(data["modified"])
    countries = data["countries"]
    assert len({c["code"] for c in countries}) == len(countries)
    assert len({c["slug"] for c in countries}) == len(countries)
    for c in countries:
        assert date.fromisoformat(c["reviewed"])
        for lang in LANGS:
            assert len(c[lang]["sections"]) >= 4 and len(c[lang]["facts"]) >= 3 and len(c["sources"]) >= 3
            assert c["slug"].endswith("-packaging-epr") and c["code"] != "BE" and re.fullmatch(r"[A-Z]{2}",c["code"])
            assert (ROOT / "assets" / "flags" / (c["code"].lower()+".svg")).exists()
    # Stage the new pages in the working tree; no network, commit or publish.
    for country in countries:
        for lang in LANGS:
            file = f'{lang}/{country["slug"]}.html'
            write(file,render(country,lang,countries))
            print(path_for(country,lang))
    changed = update_navigation(data)
    update_discovery(data,changed)
    print(f"Navigation files changed: {', '.join(changed) or 'already in sync'}")


if __name__ == "__main__":
    main()
