// Add context and a source label to the existing enquiry form.
(() => {
  const params = new URLSearchParams(window.location.search);
  const form = document.querySelector('form.form-grid');
  if (!form) return;
  const source = form.elements.namedItem('enquiry_source');
  const linkSource = params.get('source');
  const knownSources = [
    'belgium-packaging-service', 'registration-guide', 'gpsr-service',
    'belgium-epr-representative', 'us-companies', 'uk-sellers'
  ];
  if (source && knownSources.includes(linkSource)) {
    source.value = linkSource;
  }
  if (params.get('service') !== 'packaging-epr') return;
  const countries = {
    BE: ['Belgium', '比利时'], DE: ['Germany', '德国'], FR: ['France', '法国'],
    NL: ['Netherlands', '荷兰'], IT: ['Italy', '意大利'], ES: ['Spain', '西班牙'],
    PL: ['Poland', '波兰'], AT: ['Austria', '奥地利'], IE: ['Ireland', '爱尔兰'],
    SE: ['Sweden', '瑞典'], DK: ['Denmark', '丹麦'], FI: ['Finland', '芬兰'],
    PT: ['Portugal', '葡萄牙'], CZ: ['Czechia', '捷克'], SK: ['Slovakia', '斯洛伐克'],
    HU: ['Hungary', '匈牙利'], RO: ['Romania', '罗马尼亚'], GR: ['Greece', '希腊'],
    HR: ['Croatia', '克罗地亚'], SI: ['Slovenia', '斯洛文尼亚'],
    BG: ['Bulgaria', '保加利亚'], EE: ['Estonia', '爱沙尼亚'], LV: ['Latvia', '拉脱维亚'],
    LT: ['Lithuania', '立陶宛'], LU: ['Luxembourg', '卢森堡'], MT: ['Malta', '马耳他'],
    CY: ['Cyprus', '塞浦路斯']
  };
  const code = params.get('country');
  if (!Object.prototype.hasOwnProperty.call(countries, code)) return;
  const message = form.querySelector('textarea#message');
  if (!message) return;
  const hasDraft = message.value.trim() !== '';
  const zh = document.documentElement.lang.startsWith('zh');
  if (!hasDraft) {
    const mandate = code === 'BE' && linkSource === 'belgium-epr-representative';
    const enquiry = mandate
      ? ['Packaging EPR representative mandate and reporting scope', '包装 EPR 授权代表委任及申报分工']
      : ['packaging EPR registration, reporting and representation assessment', '包装 EPR 注册、申报及授权代表评估'];
    message.value = zh
      ? `咨询国家：${countries[code][1]}\n需求：${enquiry[1]}\n\n`
      : `Destination: ${countries[code][0]}\nEnquiry: ${enquiry[0]}\n\n`;
  }
  if (code !== 'BE' || !window.location.hash) return;
  const context = new URLSearchParams(window.location.hash.slice(1));
  const year = context.get('year');
  const scheme = {fost: 'Fost Plus', valipac: 'Valipac'}[context.get('scheme')];
  const materials = context.getAll('material');
  if (!/^\d{4}$/.test(year) || typeof scheme !== 'string' || !materials.length || materials.length > 12) return;
  if (!materials.every(item => item.length <= 160 && /^[^\r\n]+: [\d.e+-]+ kg$/.test(item))) return;
  if (source) source.value = 'belgium-packaging-calculator';
  if (hasDraft) return;
  message.value += [zh ? `包装年度：${year}` : `Packaging year: ${year}`,
    zh ? `回收体系：${scheme}` : `Scheme: ${scheme}`, ...materials].join('\n') + '\n';
})();
