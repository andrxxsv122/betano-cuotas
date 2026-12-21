"""NBA EXP 2 · piloto experimental (dúo rol + cercanía al umbral sobre M2). NO es producción.

Especificación tomada sin cambios de `paquetes/nba_exp2_contexto/contexto.py` (variante `duo`):
  p = expit( logit(p_M2 del lado Más) + X·w ),  sin intercepto,
  X = ((rasgo − media_entrenamiento) / max(desvío_entrenamiento, 0,01)) recortado a ±3,
  w minimiza la log-pérdida + 100·‖w‖² (L-BFGS-B), rasgos = [rol, cercania].
  rol       = proporción de titularidades en los últimos 3 − en los últimos 10 partidos con minutos > 0 (antes del día).
  cercania  = 1 si en los últimos 10 partidos jugados (no_jugo = 0) hubo 2+ valores en {umbral−1, umbral}.
  Elegible  = jugador con 6+ partidos con minutos > 0 y cuyo último equipo es uno de los dos del partido.
  Un evento por jugador, estadística, partido y umbral entero del lado Más; Menos = 1 − p(Más).

Congelamiento prospectivo (PROTOCOLO_EXP2.md): pesos, medias y desvíos ajustados UNA vez con todas las fechas del
piloto (08–18/12/2026, todas anteriores al 19/12) y fijados en `modelo_exp2_congelado.json`. No se reajustan.
Entradas en vivo: p de M2 (propio), box scores de ESPN (copia propia del espejo). Nada derivado de Prop Lab.
"""
import json, os, sys
import numpy as np, pandas as pd
from scipy.special import expit, logit
from scipy.optimize import minimize

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
PAQ = os.path.join(RAIZ, 'paquetes', 'nba_exp2_contexto')
VERSION = 'EXP2-piloto-1.0'
COLS = ['rol', 'cercania']
COMBOS = dict(ra='reb ast', pr='pts reb', pa='pts ast', sb='rob tap')
CLUB = dict(zip('Atlanta Boston Brooklyn Charlotte Chicago Cleveland Dallas Denver Detroit Golden Houston Indiana Clippers Lakers Memphis Miami Milwaukee Minnesota Orleans York Oklahoma Orlando Philadelphia Phoenix Portland Sacramento Antonio Toronto Utah Washington'.split(),
                'ATL BOS BKN CHA CHI CLE DAL DEN DET GS HOU IND LAC LAL MEM MIA MIL MIN NO NY OKC ORL PHI PHX POR SAC SA TOR UTAH WSH'.split()))


def equipo_de(nombre):
    v = [CLUB[w] for w in nombre.split() if w in CLUB]
    if len(v) != 1:
        raise ValueError(f'equipo no identificable: {nombre}')
    return v[0]


def equipos_partido(partido):
    return set(map(equipo_de, partido.split(' - ')))


def preparar_box(b):
    b = b.copy()
    for n, c in COMBOS.items():
        b[n] = b[c.split()].sum(axis=1)
    return b.sort_values('fecha', kind='stable')


def cerca_codigo(hist_jugados, stat, umbral):
    v = hist_jugados[stat].tail(10).values
    return int(((v >= umbral - 1) & (v <= umbral)).sum())


def rasgos_evento(b, dia, jugador_id, partido, stat, umbral):
    """Rasgos de un evento usando solo partidos con fecha < dia. Devuelve dict o None si no es elegible."""
    h = b[(b.fecha < dia) & (b.jugador_id == jugador_id)]
    a = h[(h.no_jugo == 0) & (h['min'] > 0)].tail(10)
    teams = equipos_partido(partido)
    if len(a) < 6 or a.equipo.iloc[-1] not in teams:
        return None
    cc = cerca_codigo(h[h.no_jugo == 0], stat, umbral)
    return dict(rol=a.titular.tail(3).mean() - a.titular.mean(), cerca_codigo=cc, cercania=int(cc >= 2))


# ---------------- ajuste (idéntico a contexto.py) ----------------
def ajustar(tr, cols=COLS):
    mu = tr[cols].mean(); sd = tr[cols].std().clip(lower=.01)
    x = ((tr[cols] - mu) / sd).clip(-3, 3).values
    off = logit(tr.M2.values); y = tr.y.values

    def loss(w):
        z = off + x @ w
        return (np.logaddexp(0, z) - y * z).sum() + 100 * w @ w, x.T @ (expit(z) - y) + 200 * w
    fit = minimize(loss, np.zeros(len(cols)), jac=True, method='L-BFGS-B')
    assert fit.success
    return dict(cols=list(cols), media=[float(mu[c]) for c in cols], desvio=[float(sd[c]) for c in cols], w=[float(v) for v in fit.x])


def aplicar(mod, p_m2_mas, R):
    mu = pd.Series(mod['media'], index=mod['cols']); sd = pd.Series(mod['desvio'], index=mod['cols'])
    X = ((R[mod['cols']] - mu) / sd).clip(-3, 3).values
    return expit(logit(np.asarray(p_m2_mas, float)) + X @ np.array(mod['w']))


# ---------------- tabla del piloto (para reproducir y congelar) ----------------
def tabla_piloto():
    """Reconstruye la tabla `d` de contexto.py (solo rol y cercania) desde base.csv y box.csv del paquete."""
    b = preparar_box(pd.read_csv(os.path.join(PAQ, 'box.csv')))
    b = b[(b.no_jugo == 0) & (b['min'] > 0)]
    t = pd.read_csv(os.path.join(PAQ, 'base.csv'))
    parts = []
    for day, x in t.groupby('fecha'):
        h = b[b.fecha < day]
        for (game, j), r in x.groupby(['partido', 'jugador_id']):
            a = h[h.jugador_id == j].tail(10)
            if len(a) < 6 or a.equipo.iloc[-1] not in equipos_partido(game):
                continue
            z = r.copy()
            z['rol'] = a.titular.tail(3).mean() - a.titular.mean()
            z['cercania'] = (z.cerca_codigo >= 2).astype(int)
            parts.append(z)
    return pd.concat(parts).sort_values('id')


def reproducir_piloto():
    """Ajuste rodante del piloto (fechas[5:]); devuelve predicciones v2_duo para comparar con prueba.csv."""
    d = tabla_piloto(); dates = sorted(d.fecha.unique()); out = []
    for day in dates[5:]:
        tr = d[d.fecha < day]; te = d[d.fecha == day].copy()
        te['v2_duo'] = aplicar(ajustar(tr), te.M2.values, te)
        out.append(te[['id', 'fecha', 'v2_duo']])
    return pd.concat(out)


def congelar(destino=os.path.join(AQUI, 'modelo_exp2_congelado.json')):
    import hashlib
    d = tabla_piloto()
    mod = ajustar(d)
    mod.update(version=VERSION, entrenamiento_fechas=sorted(d.fecha.unique().tolist()), n=int(len(d)),
               fuente_base_sha256=hashlib.sha256(open(os.path.join(PAQ, 'base.csv'), 'rb').read()).hexdigest(),
               fuente_box_sha256=hashlib.sha256(open(os.path.join(PAQ, 'box.csv'), 'rb').read()).hexdigest(),
               nota='Ajustado una sola vez con todas las fechas del piloto (anteriores al 19/12/2026). No se reajusta.')
    json.dump(mod, open(destino, 'w'), indent=1, ensure_ascii=False)
    return mod


def cargar_modelo(ruta=os.path.join(AQUI, 'modelo_exp2_congelado.json')):
    return json.load(open(ruta))


# ---------------- predicción en vivo ----------------
def mapa_jugadores(b, dia):
    """Nombre normalizado -> jugador_id, solo si el nombre es único en los box scores anteriores al día."""
    sys.path.insert(0, os.path.join(RAIZ, 'herramientas'))
    from comun import nm
    h = b[b.fecha < dia][['jugador', 'jugador_id']].drop_duplicates()
    h = h.assign(k=h.jugador.map(nm))
    g = h.groupby('k').jugador_id.nunique()
    unicos = h[h.k.isin(g[g == 1].index)].drop_duplicates('k')
    return dict(zip(unicos.k, unicos.jugador_id)), set(g[g > 1].index)


def predecir(mod, P, b, dia):
    """P = salida de m2.predecir para un corte (todas las filas). Devuelve (filas con p_exp2, conteo de exclusiones)."""
    sys.path.insert(0, os.path.join(RAIZ, 'herramientas'))
    from comun import nm
    b = preparar_box(b)
    ids, ambiguos = mapa_jugadores(b, dia)
    ev = P[(P.tipo_ref == P.tipo) & ((P.tipo == 'hito') | (P.lado == 'Más'))].drop_duplicates('evento')
    excl = {'sin_box_o_nombre_ambiguo': 0, 'no_elegible': 0}
    R = []
    for e in ev.itertuples():
        k = nm(e.jugador)
        if k not in ids or k in ambiguos:
            excl['sin_box_o_nombre_ambiguo'] += 1; continue
        f = rasgos_evento(b, dia, ids[k], e.partido, e.mercado, e.umbral_mas)
        if f is None:
            excl['no_elegible'] += 1; continue
        f.update(evento=e.evento, jugador_id=int(ids[k]), p_m2_mas=float(e.p_m2) if e.lado == 'Más' or e.tipo == 'hito' else 1 - float(e.p_m2))
        R.append(f)
    if not R:
        return P.iloc[0:0].assign(p_exp2=[]), excl
    R = pd.DataFrame(R)
    R['p_exp2_mas'] = aplicar(mod, R.p_m2_mas.values, R)
    Q = P.merge(R, on='evento', how='inner', validate='m:1')
    Q['p_exp2'] = np.where(Q.lado == 'Menos', 1 - Q.p_exp2_mas, Q.p_exp2_mas)
    Q['dif_exp2'] = Q.p_exp2 - 1 / Q.cuota
    return Q, excl
