#!/usr/bin/env python3
"""Auditoría automática de ucapital.mx.
Revisa las fichas publicadas y avisa de errores (detienen la revisión en GitHub y llega un correo)
y de avisos (se listan en el reporte). Reglas editables en _data/auditoria.yml.
Uso: python3 _scripts/auditoria.py   (escribe el reporte también en $GITHUB_STEP_SUMMARY si existe)"""
import yaml, glob, os, re, sys, datetime, unicodedata

def norm(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")

MESES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}
def fecha_es(t):
    m = re.match(r"\s*(\d{1,2}) de (\w+) de (\d{4})", norm(t or ""))
    if not m or m.group(2) not in MESES: return None
    return datetime.date(int(m.group(3)), MESES[m.group(2)], int(m.group(1)))

R = yaml.safe_load(open("_data/auditoria.yml", encoding="utf-8"))
hoy = datetime.date.today()
errores, avisos, props = [], [], []

for f in sorted(glob.glob("_propiedades/*.md")):
    slug = os.path.basename(f)[:-3]
    texto = open(f, encoding="utf-8").read()
    partes = texto.split("\n---", 1)
    try:
        d = yaml.safe_load(partes[0].lstrip("-")) or {}
    except Exception as e:
        errores.append(f"**{slug}**: el archivo no se puede leer ({e})."); continue
    if d.get("publicado") is False or d.get("datos_de_ejemplo"): continue
    d["_slug"] = slug; props.append(d)
    nombre = d.get("nombre", slug)

    # Palabras prohibidas (bonos, socios, desarrolladoras)
    permitidas = [norm(x) for x in (R.get("excepciones") or {}).get(slug, [])]
    tn = norm(texto)
    for w in R.get("prohibidas", []):
        if norm(w) in permitidas: continue
        if re.search(r"(?<![a-z])" + re.escape(norm(w)) + r"(?![a-z])", tn):
            errores.append(f"**{nombre}**: aparece \"{w}\", que no debe publicarse.")

    # Precio y fotos
    modelos = d.get("modelos") or []
    precios = [m.get("precio") for m in modelos if (m.get("precio") or 0) > 0]
    if not precios and not (d.get("precio") or 0) > 0:
        avisos.append(f"**{nombre}**: no tiene ningún precio cargado.")
    for foto in [d.get("portada")] + list(d.get("fotos") or []):
        if foto and not os.path.exists(foto.lstrip("/")):
            errores.append(f"**{nombre}**: falta la foto {foto}.")
    for m in modelos:
        if m.get("disponibles") == 0:
            avisos.append(f"**{nombre}**: el modelo {m.get('nombre')} tiene 0 disponibles (no debería publicarse).")

    # Fecha de precios
    fp = fecha_es(d.get("precios_actualizados"))
    if not fp:
        avisos.append(f"**{nombre}**: no tiene fecha de actualización de precios.")
    elif (hoy - fp).days > R.get("dias_precios", 30) and slug not in (R.get("sin_aviso_precios") or []):
        avisos.append(f"**{nombre}**: precios sin actualizar desde el {d.get('precios_actualizados')} ({(hoy - fp).days} días).")

    # Promociones
    for p in d.get("promociones") or []:
        h = p.get("hasta")
        if not h and p.get("permanente"):
            continue
        if not h:
            avisos.append(f"**{nombre}**: tiene una promoción sin fecha de vencimiento; confirmar si sigue vigente.")
        else:
            h = h if isinstance(h, datetime.date) else datetime.date.fromisoformat(str(h))
            if h < hoy:
                avisos.append(f"**{nombre}**: la promoción venció el {h.isoformat()} (ya no se muestra, pero conviene quitarla).")
            elif (h - hoy).days <= 3:
                avisos.append(f"**{nombre}**: la promoción vence el {h.isoformat()}.")

# Identificador interno (UC-C, UC-D, UC-L, UC-P): obligatorio y sin repetir
vistos = {}
for d in props:
    n = d.get("nombre", d["_slug"]); i = d.get("id_interno")
    if not re.fullmatch(r"UC-[CDLP]-\d{3}", str(i or "")):
        errores.append(f"**{n}**: falta el identificador interno (id_interno) o está mal escrito."); continue
    for k in [i] + [m["id_interno"] for m in d.get("modelos") or [] if m.get("id_interno")]:
        if k in vistos: errores.append(f"**{n}**: el identificador {k} ya lo usa {vistos[k]}.")
        vistos[k] = n

# Pisos de los anuncios de Google Ads
for piso in R.get("pisos_anuncios", []):
    n = sum(1 for d in props if all(d.get(k) == piso[k] for k in ("tipo", "zona", "estatus") if k in piso))
    if n < piso["minimo"]:
        errores.append(f"**Google Ads**: {piso['nombre']}: hoy hay {n}, menos que el mínimo de {piso['minimo']}. Avisar al proyecto de Google Ads.")

rep = [f"# Auditoría de ucapital.mx · {hoy.isoformat()}", "",
       f"Propiedades publicadas: **{len(props)}** · Errores: **{len(errores)}** · Avisos: **{len(avisos)}**", ""]
rep += ["## Errores (hay que corregir)", ""] + [f"- {e}" for e in errores] + ([""] if errores else ["- Ninguno", ""])
rep += ["## Avisos (revisar)", ""] + [f"- {a}" for a in avisos] + ([] if avisos else ["- Ninguno"])
salida = "\n".join(rep)
print(salida)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(salida + "\n")
sys.exit(1 if errores else 0)
