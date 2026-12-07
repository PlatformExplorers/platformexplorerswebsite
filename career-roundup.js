(() => {
  const article = document.querySelector('.career-roundup');
  if (!article) return;
  const toc = article.querySelector('.career-toc details');
  const compact = window.matchMedia('(max-width: 960px)');
  const setToc = () => { if (toc) toc.open = !compact.matches; };
  setToc();
  compact.addEventListener('change', setToc);
  article.querySelector('.career-region-jump')?.addEventListener('click', () => {
    if (toc) toc.open = true;
  });
  article.querySelectorAll('.career-toc a').forEach(link => {
    link.addEventListener('click', () => {
      if (compact.matches && toc) toc.open = false;
    });
  });
  const copy = article.querySelector('[data-copy-url]');
  copy?.addEventListener('click', async () => {
    const status = article.querySelector('.career-copy-status');
    try {
      await navigator.clipboard.writeText(copy.dataset.copyUrl);
      status.textContent = 'Article link copied.';
    } catch {
      status.textContent = 'Copy this link: ' + copy.dataset.copyUrl;
    }
  });
  if ('IntersectionObserver' in window) {
    const sections = [...article.querySelectorAll('.career-region h2')];
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        article.querySelectorAll('.career-toc a').forEach(link => {
          if (link.hash === '#' + entry.target.id) link.setAttribute('aria-current', 'location');
          else link.removeAttribute('aria-current');
        });
      }
    }, { rootMargin: '0px 0px -65% 0px' });
    sections.forEach(section => observer.observe(section));
  }
})();
