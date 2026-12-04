"""Regénère index.html, sitemap.xml et robots.txt à partir de tools/template.html et articles.json.
Usage : python3 tools/build.py   (depuis la racine du dépôt)"""
import json, html, re, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE='https://bilaloppi1-dot.github.io/DTV-INFOS'
src=open(f'{ROOT}/tools/template.html',encoding='utf-8').read()
d=json.load(open(f'{ROOT}/articles.json',encoding='utf-8'))
cut=src.index('<header class="g">'); head,body=src[:cut],src[cut:]
head=re.sub(r'<title>.*?</title>\n','',head)
head=re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>\n','',head)
head=re.sub(r'<link rel="icon" href="data:[^>]*>\n','',head)
une=next((a for a in d['articles'] if a.get('une')),d['articles'][0])
e=lambda t:html.escape(str(t),quote=True)
desc="DTV INFOS, l'information en continu : actualité du Tchad, de l'Afrique centrale, de l'Afrique de l'Ouest et du monde, économie, sport avec résultats et classements, reportages vidéo. Mis à jour toutes les heures."
ld=[{"@context":"https://schema.org","@type":"NewsMediaOrganization","name":"DTV INFOS","slogan":"Le monde, en direct","url":SITE+'/',"logo":SITE+'/icon-512.png'},
    {"@context":"https://schema.org","@type":"WebSite","name":"DTV INFOS","inLanguage":"fr","url":SITE+'/'}]
ld+= [{"@context":"https://schema.org","@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"name":a["titre"]} for i,a in enumerate(d['articles'][:10])]}]
ldjson=json.dumps(ld,ensure_ascii=False).replace('<','\\u003c')
meta=f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>DTV INFOS : actualité du Tchad, de l'Afrique et du monde, sport et vidéos</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#0b0b0c">
<link rel="canonical" href="{SITE}/">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="icon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<meta property="og:type" content="website">
<meta property="og:site_name" content="DTV INFOS">
<meta property="og:locale" content="fr_FR">
<meta property="og:url" content="{SITE}/">
<meta property="og:title" content="DTV INFOS : le monde, en direct">
<meta property="og:description" content="{e('À la une : '+une['titre'])}">
<meta property="og:image" content="{SITE}/og-image.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="DTV INFOS : le monde, en direct">
<meta name="twitter:description" content="{e('À la une : '+une['titre'])}">
<meta name="twitter:image" content="{SITE}/og-image.png">
<script type="application/ld+json">{ldjson}</script>
'''
seo='<section class="g" id="seo-list"><div class="in"><h2>À la une : '+e(d.get('maj',''))+'</h2>'+''.join(f'<article><h3>{e(a["titre"])}</h3><p>{e(a["chapo"])}</p></article>' for a in d['articles'])+'</div></section>\n'
body=body.replace('<main>\n','<main>\n'+seo,1)
open(f'{ROOT}/index.html','w',encoding='utf-8').write(meta+head+'</head>\n<body>\n'+body+'\n</body>\n</html>\n')
open(f'{ROOT}/robots.txt','w').write(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
open(f'{ROOT}/sitemap.xml','w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{SITE}/</loc><lastmod>{d["edition"]}</lastmod><changefreq>hourly</changefreq><priority>1.0</priority></url></urlset>\n')
print('build ok :', une['titre'])
