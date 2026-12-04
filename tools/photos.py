"""Choisit une photo libre de droits (Wikimedia Commons) pour chaque article de articles.json
et pour chaque plan des reportages vidéo (clé "v:<key>" dans photos.json, fichier photos/v-<key>.jpg).
Usage : python3 tools/photos.py   (depuis la racine du dépôt)

- Recherche : champ "photo" de l'article (mots-clés donnés par la rédaction), sinon son "lieu".
  Plans vidéo : champ "photo" du plan, sinon celui de l'article lié ; une photo n'est jamais réutilisée.
- Licences acceptées : domaine public, CC0, CC BY, CC BY-SA (crédit et licence affichés sous la photo).
- Écrit photos/<id>.jpg (960 px de large) et photos.json ; supprime les photos des articles retirés.
- Une photo déjà choisie est gardée tant que la recherche de l'article ne change pas.
Affiche la liste des fichiers ajoutés et supprimés (pour la publication sur l'artifact)."""
import io, json, os, re, html, time, urllib.error, urllib.parse, urllib.request, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://commons.wikimedia.org/w/api.php'
UA = {'User-Agent': 'DTV-INFOS/1.0 (https://bilaloppi1-dot.github.io/DTV-INFOS/; photo credits shown on site) python-urllib'}
OK_LIC = re.compile(r'^(cc0|public domain|pd\b|pd-|cc[ -]by(-sa)?[ -]?\d)', re.I)
BAD = re.compile(r'logo|map|carte|flag|drapeau|coat of arms|blason|diagram|chart|graph|icon|seal|signature|locator|svg|conference|meetup|wikimania|embassy|sleeping', re.I)
WIDTH = 960
BUDGET = int(os.environ.get('PHOTOS_BUDGET', '480'))  # secondes de téléchargement par exécution


def get(url, raw=False):
    for k in range(5):
        time.sleep(3)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                b = r.read()
            return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 4:
                raise
            time.sleep(min(90, int(e.headers.get('Retry-After') or 0) + 5 or 10 * (k + 1)))


def text(v):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', v or ''))).strip()


def search(q, used):
    p = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': q + ' filetype:bitmap',
         'gsrnamespace': 6, 'gsrlimit': 20, 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size|mime',
         'iiurlwidth': WIDTH}
    pages = get(API + '?' + urllib.parse.urlencode(p)).get('query', {}).get('pages', {})
    best = None
    for pg in sorted(pages.values(), key=lambda x: x.get('index', 99)):
        ii = (pg.get('imageinfo') or [{}])[0]
        md = ii.get('extmetadata', {})
        lic = text(md.get('LicenseShortName', {}).get('value'))
        if ii.get('mime') != 'image/jpeg' or not OK_LIC.match(lic) or BAD.search(pg['title']):
            continue
        w, h = ii.get('width', 0), ii.get('height', 0)
        if w < 800 or h < 450 or pg['title'] in used:
            continue
        score = (w >= h * 1.25) * 2 + (w >= 1600)
        if best is None or score > best[0]:
            best = (score, pg, ii, md, lic)
        if score == 3:
            break
    return best


def main():
    d = json.load(open(f'{ROOT}/articles.json', encoding='utf-8'))
    pj = f'{ROOT}/photos.json'
    old = json.load(open(pj, encoding='utf-8')) if os.path.exists(pj) else {}
    os.makedirs(f'{ROOT}/photos', exist_ok=True)
    new, added = {}, []
    used = {v['titre'] for v in old.values()}
    arts = {a['id']: a for a in d['articles']}
    items = []  # (clé photos.json, fichier, recherche, recherches de secours, libellé)
    for a in d['articles']:
        q = (a.get('photo') or a.get('lieu') or '').strip()
        items.append((a['id'], f"photos/{a['id']}.jpg", q, [a.get('lieu') or ''], a['id']))
    for v in d.get('videos', []):
        a = arts.get(v.get('article'), {})
        for pl in v.get('plans', []):
            k = re.sub(r'[^a-z0-9-]', '-', str(pl.get('key', '')).lower()).strip('-')
            if not k:
                continue
            q = (pl.get('photo') or a.get('photo') or a.get('lieu') or '').strip()
            items.append(('v:' + k, f'photos/v-{k}.jpg', q, [a.get('photo') or '', a.get('lieu') or ''], 'vidéo ' + k))
    t0 = time.time()
    for key, f, q, alt, label in items:
        prev = old.get(key)
        if time.time() - t0 > BUDGET:
            if prev:
                new[key] = prev  # pas le temps : on garde l'ancienne photo, la prochaine exécution reprendra
            continue
        if prev and prev.get('q') == q and os.path.exists(f"{ROOT}/{prev['f']}"):
            new[key] = prev
            continue
        if not q:
            continue
        tries = [q] + [t for t in alt if t and t != q] + [q.split(',')[0]]
        hit = None
        for t in tries:
            try:
                hit = search(t, used)
            except Exception as e:
                print('  recherche impossible :', t, e, file=sys.stderr)
            if hit:
                break
        if not hit:
            print('  aucune photo pour', label, file=sys.stderr)
            continue
        _, pg, ii, md, lic = hit
        try:
            img = get(re.sub(r'^https://thumb\.wikimedia\.org/', 'https://upload.wikimedia.org/', ii['thumburl']).split('?')[0], raw=True)
            if img[:2] != b'\xff\xd8':
                raise ValueError('pas un JPEG')
            try:
                from PIL import Image
                im = Image.open(io.BytesIO(img)).convert('RGB')
                im.thumbnail((WIDTH, WIDTH))
                im.save(f'{ROOT}/{f}', 'JPEG', quality=74, optimize=True, progressive=True)
            except ImportError:
                open(f'{ROOT}/{f}', 'wb').write(img)
        except Exception as e:
            print('  téléchargement impossible :', label, e, file=sys.stderr)
            continue
        used.add(pg['title'])
        new[key] = {'f': f, 'q': q, 'titre': pg['title'],
                        'auteur': text(md.get('Artist', {}).get('value'))[:80] or 'Auteur inconnu',
                        'licence': lic, 'licUrl': md.get('LicenseUrl', {}).get('value', ''),
                        'page': ii.get('descriptionurl', '')}
        added.append(f)
        json.dump({**old, **new}, open(pj, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)  # progrès sauvegardé
    # édition précédente ("avant") encore affichée jusqu'à l'heure pile : on garde ses photos
    av = d.get('avant') or {}
    keep = {a.get('id') for a in av.get('articles', [])}
    keep |= {'v:' + re.sub(r'[^a-z0-9-]', '-', str(pl.get('key', '')).lower()).strip('-')
             for v in av.get('videos', []) for pl in v.get('plans', [])}
    for k in keep:
        if k in old and k not in new and os.path.exists(f"{ROOT}/{old[k]['f']}"):
            new[k] = old[k]
    removed = []
    for fn in os.listdir(f'{ROOT}/photos'):
        f = 'photos/' + fn
        if f not in {v['f'] for v in new.values()} and not os.path.isdir(f'{ROOT}/{f}'):
            os.remove(f'{ROOT}/{f}')
            removed.append(f)
    json.dump(new, open(pj, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(json.dumps({'photos': len(new), 'articles': len(d['articles']), 'ajoutees': added, 'supprimees': removed}, ensure_ascii=False))


main()
