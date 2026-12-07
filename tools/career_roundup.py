"""Reusable, build-time layout for curated career opportunity articles."""
import datetime as dt
import html
import re
from collections import OrderedDict
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit, quote

import yaml


def esc(value):
    return html.escape(str(value), quote=True)


def clean_url(value):
    url = urlsplit(value)
    if url.scheme != 'https' or not url.netloc or url.username or url.password:
        raise ValueError('Recruitment links must be public HTTPS URLs')
    query = [(key, val) for key, val in parse_qsl(url.query, keep_blank_values=True)
             if not key.lower().startswith('utm_') and key.lower() not in {'fbclid', 'gclid'}]
    return urlunsplit((url.scheme, url.netloc, url.path, urlencode(query), url.fragment))


def load_opportunities(path, loader):
    data = yaml.load(path.read_text(encoding='utf-8'), Loader=loader)
    jobs = data.get('opportunities') if isinstance(data, dict) else None
    if not isinstance(jobs, list) or not jobs:
        raise ValueError('Add a non-empty opportunities list')
    seen_ids, seen_urls = set(), set()
    for job in jobs:
        for key in ('company', 'title', 'region', 'level', 'sourceType'):
            if not isinstance(job.get(key), str) or not job[key].strip():
                raise ValueError(f'Opportunity needs {key}')
        if type(job.get('id')) is not int or job['id'] in seen_ids:
            raise ValueError('Opportunity IDs must be unique integers')
        seen_ids.add(job['id'])
        job['url'] = clean_url(job['url'])
        if job['url'] in seen_urls:
            raise ValueError('Duplicate recruitment URL')
        seen_urls.add(job['url'])
        if not isinstance(job.get('details'), dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in job['details'].items()):
            raise ValueError('Each opportunity needs text details')
        if not all(job['details'].get(k) for k in ('Location', 'Experience', 'Application deadline')) or not (job['details'].get('Skills') or job['details'].get('Fields')):
            raise ValueError('Opportunity needs location, experience, skills and deadline')
        if job.get('status') not in (None, 'expired', 'closed'):
            raise ValueError('Unknown opportunity status')
    dt.date.fromisoformat(str(data['checkedOn']))
    return jobs, str(data['checkedOn'])


def region_id(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


def outbound(url, label, css='', extra=''):
    return f'<a class="{esc(css)}" href="{esc(url)}" target="_blank" rel="noopener noreferrer" {extra}>{esc(label)}</a>'


def promo(kind, placement):
    if kind == 'discord':
        label, title = 'FIND YOUR COMMUNITY', "Your career journey doesn't have to be a solo one."
        paragraphs = ['Connect with a global community of technology enthusiasts, aspiring professionals, career changers and experienced practitioners.', 'Discover career opportunities, share knowledge, collaborate, access learning resources and build meaningful professional connections.']
        link = outbound('https://discord.gg/9USF3U8Ch', 'Join Our Free Discord Community', 'career-cta', f'data-career-cta="discord" data-placement="{placement}"')
        supporting = 'Learn together. Connect globally. Grow professionally.'
        icon = '<svg width="28" height="28" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M4 5h20v14H12l-6 4v-4H4z"/></svg>'
    else:
        label, title = 'STAY IN THE LOOP', 'Your next opportunity could be in your inbox.'
        paragraphs = ['Get global career opportunities, internships, graduate programmes, scholarships, learning resources and professional development insights delivered straight to your inbox.', 'Join the Platform Explorers newsletter and stay informed about opportunities that can help you take the next step in your career.']
        supporting = 'Learn. Connect. Grow.'
        icon = '<svg width="28" height="28" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><rect x="3" y="5" width="22" height="18" rx="1"/><path d="m3 6 11 9L25 6"/></svg>'
        if kind == 'compact':
            title = "Don't miss the next career opportunity roundup."
            paragraphs = ['Subscribe to our free newsletter for more global technology jobs, internships, scholarships, learning resources and community updates.']
        link = f'<a class="career-cta" href="/newsletter.html" data-career-cta="newsletter" data-placement="{placement}">{"Keep Me Updated" if kind == "compact" else "Subscribe to Our Free Newsletter"}</a>'
    return f'<aside class="career-promo career-promo-{kind}" aria-label="{esc(title)}">{icon}<p class="career-promo-label">{label}</p><h2>{esc(title)}</h2>{"".join("<p>"+esc(p)+"</p>" for p in paragraphs)}{link}<p class="career-supporting">{supporting}</p></aside>'


def sharing(canonical, title):
    u, t = quote(canonical, safe=''), quote(title, safe='')
    links = [('LinkedIn', 'https://www.linkedin.com/sharing/share-offsite/?url='+u),
             ('WhatsApp', 'https://wa.me/?text='+t+'%20'+u),
             ('Facebook', 'https://www.facebook.com/sharer/sharer.php?u='+u),
             ('X', 'https://twitter.com/intent/tweet?url='+u+'&text='+t)]
    return '<div class="career-share" role="group" aria-label="Share this article"><span>Share this roundup</span>'+''.join(outbound(url, name, '', f'aria-label="Share article on {name} (opens in a new tab)"') for name,url in links)+f'<button type="button" class="career-copy" data-copy-url="{esc(canonical)}">Copy article link</button><span class="career-copy-status" role="status" aria-live="polite"></span></div>'


def render(post, intro, jobs, checked):
    start = dt.date.fromisoformat(str(post.get('editionStart', post['date'])))
    end = dt.date.fromisoformat(str(post.get('editionEnd', start + dt.timedelta(days=6))))
    if end < start:
        raise ValueError('The edition end cannot be before its start')
    edition = (f'{start.day}–{end.day} {end:%B %Y}' if start.year == end.year and start.month == end.month
               else f'{start.day} {start:%B %Y} – {end.day} {end:%B %Y}')
    groups = OrderedDict()
    for job in jobs:
        groups.setdefault(job['region'], []).append(job)
    nav = ''.join(f'<a href="#{region_id(name)}">{esc(name)} <span>{len(entries)}</span></a>' for name, entries in groups.items())
    toc = f'<aside class="career-toc" id="browse-regions"><details open><summary>Browse by region</summary><nav aria-label="Career opportunities by region">{nav}<a href="#career-community">Stay connected</a><a href="#recruitment-disclaimer">Important information</a></nav></details></aside>'
    sections = []
    number = 0
    for name, entries in groups.items():
        parts = [f'<section class="career-region" aria-labelledby="{region_id(name)}"><header class="career-region-heading"><h2 id="{region_id(name)}">{esc(name)}</h2><p>{len(entries)} {"opportunity" if len(entries)==1 else "opportunities"}</p></header>']
        for job in entries:
            number += 1
            details = dict(job['details'])
            details.setdefault('Employment type', 'Not disclosed')
            fields = ''.join(f'<div class="{"career-detail-wide" if key in ("Skills", "Eligibility", "Application deadline", "Additional benefits") else ""}"><dt>{esc(key)}</dt><dd>{esc(value)}</dd></div>' for key,value in details.items())
            status = f'<p class="career-status">{esc(job["status"].title())}</p>' if job.get('status') else ''
            attrs = f'data-company="{esc(job["company"])}" data-job-title="{esc(job["title"])}" data-region="{esc(name)}"'
            apply_label = 'View vacancy' if job.get('status') else 'Apply Now'
            apply = outbound(job['url'], apply_label, 'career-apply', f'aria-label="{esc(apply_label)}: {esc(job["title"])} at {esc(job["company"])} (opens in a new tab)" data-career-apply {attrs}')
            raw = outbound(job['url'], job['url'], 'career-source-url', f'data-career-apply {attrs}')
            parts.append(f'<article class="career-job" id="opportunity-{job["id"]}"><p class="career-company">{number:02d} / {esc(job["company"])}</p><h3>{esc(job["title"])}</h3><p class="career-level">{esc(job["level"])}</p>{status}<dl class="career-details">{fields}</dl><div class="career-job-footer">{apply}<p class="career-source-type">{esc(job["sourceType"])}</p>{raw}</div></article>')
        parts.append('</section>')
        if name == 'Africa': parts.append(promo('newsletter','after-africa'))
        if name == 'Europe': parts.append(promo('discord','after-europe'))
        if name == 'Middle East': parts.append(promo('compact','after-middle-east'))
        sections.extend(parts)
    canonical = 'https://platformexplorers.com/blog/'+post['slug']+'/'
    closing = '''<section class="career-community" id="career-community"><h2>There's more to Platform Explorers!</h2><p>At Platform Explorers, we are committed to creating opportunities for individuals to learn, connect, gain practical experience and build meaningful careers in technology.</p><p>Whether you're just starting your career, transitioning into technology or looking to take the next step professionally, we would love for you to be part of our growing global community.</p><p>Not currently looking for a new role? Share these opportunities with someone who might benefit from them. You never know whose career journey you could positively impact by sharing an opportunity.</p><div class="career-actions">'''+outbound('https://discord.gg/9USF3U8Ch','Join Our Discord Community','career-cta','data-career-cta="discord" data-placement="closing"')+'''<a class="career-cta career-cta-secondary" href="/newsletter.html" data-career-cta="newsletter" data-placement="closing">Subscribe to Our Newsletter</a></div><p>We wish you all the best with your applications!</p><p>Until next time, keep exploring! 🚀</p><p>The Platform Explorers Team<br><strong>Learn. Connect. Grow.</strong></p></section>'''
    disclaimer = '''<aside class="career-disclaimer" id="recruitment-disclaimer" aria-labelledby="disclaimer-heading"><h2 id="disclaimer-heading">Important recruitment information</h2><p>Platform Explorers is sharing these opportunities for informational purposes to support our community's career development. We are not the recruiting organisation and are not affiliated with the recruitment process.</p><p>Please review the eligibility requirements, work authorisation requirements, salary information and application deadlines on the respective recruitment websites before applying. Vacancies may close without prior notice.</p><p><strong>Never pay anyone to secure a job interview or employment opportunity.</strong></p></aside>'''
    brand = f'<div class="career-edition" aria-label="Roundup overview"><span><strong>{len(jobs)}</strong> career opportunities</span><span><strong>{len(groups)}</strong> regions &amp; remote locations</span><span><strong>Edition week</strong>{esc(edition)}</span></div>'
    content = f'<div class="career-layout">{toc}<div class="career-content"><div class="career-intro">{intro}<p class="career-availability">The edition week identifies this roundup, not a shared application window. Each opportunity has its own deadline and may close earlier. Please check availability and requirements on the recruitment page before applying; remote roles may have country or work-authorisation restrictions.</p></div>'+''.join(sections)+closing+disclaimer+'</div></div>'
    return brand + sharing(canonical, post['title']) + content
