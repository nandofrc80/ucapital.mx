#!/usr/bin/env python3
"""Genera el inventario de ucapital.mx (para consulta por voz) a partir de _propiedades/*.md.
Uso: python3 _scripts/inventario.py > inventario.md"""
import yaml, glob, datetime, re

def money(v):
    return f"${v:,.0f}" if isinstance(v,(int,float)) and v else ""

def num(v):
    if v in (None,""): return ""
    if isinstance(v,float) and v.is_integer(): v=int(v)
    return str(v)

def rango(a,b,fmt=num):
    if a in (None,"",0): return ""
    if b and b!=a: return f"{fmt(a)} a {fmt(b)}"
    return fmt(a)

props=[]
for f in sorted(glob.glob('_propiedades/*.md')):
    slug=f.split('/')[-1][:-3]
    d=yaml.safe_load(open(f,encoding='utf-8').read().split('\n---\n')[0].lstrip('-'))
    if not d.get('publicado') or d.get('datos_de_ejemplo'): continue
    d['slug']=slug; props.append(d)

hoy=datetime.date.today()
out=[]
out.append(f"# Inventario U·Capital — casas, departamentos y terrenos publicados en ucapital.mx")
out.append(f"Generado el {hoy.isoformat()} a partir de las fichas de la página. Solo incluye unidades libres o disponibles. Precios en pesos mexicanos (MXN).")
out.append("")
out.append("Campos por modelo: rec = recámaras · baños · plantas · RecPB = recámara en planta baja · alberca propia · const = m² de construcción · terreno = m² de terreno · precio (desde–hasta) · disp = unidades disponibles · entrega.")
out.append("")
for tipo,titulo in [('Casa','CASAS (incluye townhouses)'),('Departamento','DEPARTAMENTOS'),('Terreno','TERRENOS')]:
    grupo=[p for p in props if p.get('tipo')==tipo]
    grupo.sort(key=lambda p:(p.get('zona') or '', p.get('nombre') or ''))
    out.append(f"## {titulo} — {len(grupo)} desarrollos")
    out.append("")
    for p in grupo:
        modelos=[m for m in (p.get('modelos') or []) if (m.get('disponibles') is None or m.get('disponibles')>0)]
        if not modelos: continue
        precios=[m.get('precio') for m in modelos if m.get('precio')]
        out.append(f"### {p['nombre']} · {p.get('zona','')}")
        if p.get('id_interno'): out.append(f"- ID: {p['id_interno']}")
        linea=[f"Estatus: {p.get('estatus','')}", f"Entrega: {p.get('entrega','')}"]
        if p.get('privada')=='si': linea.append("Privada con seguridad")
        if precios: linea.append(f"Desde {money(min(precios))}")
        out.append("- " + " · ".join(x for x in linea if x and not x.endswith(': ')))
        if p.get('resumen'): out.append(f"- Resumen: {p['resumen']}")
        if p.get('amenidades'): out.append("- Amenidades: " + ", ".join(p['amenidades']))
        pago=" ".join(x for x in [p.get('apartado',''), ("Enganche: "+p['enganche']) if p.get('enganche') else '', ("Financiamiento: "+p['financiamiento']) if p.get('financiamiento') else ''] if x)
        if pago: out.append(f"- Pago: {pago}")
        for pr in p.get('promociones') or []:
            h=pr.get('hasta')
            try:
                if h and datetime.date.fromisoformat(str(h))<hoy: continue
            except Exception: pass
            out.append(f"- Promoción vigente (hasta {h}): {pr.get('texto','')}")
        out.append(f"- Página: https://ucapital.mx/propiedades/{p['slug']}/")
        for m in modelos:
            partes=[]
            if m.get('recamaras') not in (None,""): partes.append(f"{rango(m.get('recamaras'),m.get('recamaras_max'))} rec")
            if m.get('banos') not in (None,""): partes.append(f"{num(m.get('banos'))} baños")
            if m.get('plantas'): partes.append(f"{num(m['plantas'])} planta{'s' if m['plantas']!=1 else ''}")
            elif m.get('niveles'): partes.append(str(m['niveles']))
            if m.get('recamara_pb') in ('si','no'): partes.append(f"RecPB {m['recamara_pb']}")
            if m.get('alberca') in ('si','no'): partes.append(f"alberca {m['alberca']}")
            c=rango(m.get('construccion'),m.get('construccion_max'))
            if c: partes.append(f"const {c} m²")
            t=rango(m.get('terreno') or m.get('terreno_desde'), m.get('terreno_max'))
            if t: partes.append(f"terreno {t} m²")
            pr=rango(m.get('precio'),m.get('precio_max'),money)
            if pr: partes.append(pr)
            if m.get('disponibles') is not None: partes.append(f"disp {m['disponibles']}")
            if m.get('entrega'): partes.append(f"entrega {m['entrega']}")
            out.append(f"  - {m.get('nombre','')}: " + " · ".join(partes))
            extra=m.get('adicionales')
            if extra: out.append(f"    - Nota: {re.sub(r'\s+',' ',str(extra))}")
        out.append("")
print("\n".join(out))
