"""Effacement ponctuel des dates des matchs à venir (6 décembre 2026).

Les premiers imports du calendrier officiel ont mis la date de TOUS les matchs ; Joris, lui,
écrit la date le jour du match. Olivier a demandé d'effacer les dates des matchs à venir.
On part de la version ACTUELLE du nuage et on retire state.dates[id] pour chaque match :
  - daté APRÈS aujourd'hui (les matchs du jour gardent leur date) ;
  - sans score (un match à venir avec un score, c'est Joris qui l'a écrit : on n'y touche pas).
APPLIQUER=1 pour écrire ; sinon simple essai à blanc.
"""
import json, os, time, urllib.request, collections

SB = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/carnet"
CLE = os.environ["SUPABASE_KEY"]
APPLIQUER = os.environ.get("APPLIQUER") == "1"
LIGNE = "champ_district_2627"
H = {"apikey": CLE, "Authorization": "Bearer " + CLE}

def http(url, methode="GET", corps=None, entetes=None):
    donnees = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(url, data=donnees, method=methode, headers=dict(H, **(entetes or {})))
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()

aujourdhui = time.strftime("%Y-%m-%d", time.localtime(time.time() + 3600))   # heure de Paris (hiver)
cur = json.loads(http(SB + "?id=eq." + LIGNE + "&select=data,updated_at"))[0]
st = cur["data"]; st.pop("_src", None)
dates, scores = st.get("dates") or {}, st.get("scores") or {}
rempli = lambda v: v not in (None, "")
compte = collections.Counter(); gardes = 0
for dv in st.get("divisions", []):
    for p in dv.get("poules", []):
        for m in p.get("matchs", []):
            d = (dates.get(m["id"]) or {}).get("date") or ""
            if d <= aujourdhui:
                continue
            sc = scores.get(m["id"]) or {}
            if rempli(sc.get("h")) or rempli(sc.get("a")):
                gardes += 1; continue
            del dates[m["id"]]
            compte[dv.get("nom", "?")] += 1
print("::notice::Nuage du %s, aujourd'hui = %s : %d dates de matchs a venir effacees (%s). %d match(s) a venir avec score gardes. %s"
      % (cur["updated_at"][:16], aujourdhui, sum(compte.values()),
         ", ".join("%s %d" % kv for kv in sorted(compte.items())), gardes,
         "ECRIT" if APPLIQUER else "essai a blanc, rien ecrit"))
if APPLIQUER:
    st["_src"] = "effacer-dates-futures-2026-12-06"
    http(SB, "POST", {"id": LIGNE, "data": st, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())},
         {"Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal"})
    relu = json.loads(http(SB + "?id=eq." + LIGNE + "&select=data"))[0]["data"]
    reste = sum(1 for dv in relu["divisions"] for p in dv["poules"] for m in p["matchs"]
                if ((relu["dates"].get(m["id"]) or {}).get("date") or "") > aujourdhui)
    print("::notice::Relu dans le nuage : %d match(s) a venir ont encore une date (ceux avec un score)." % reste)
