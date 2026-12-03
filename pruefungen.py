"""
Prüfungen für Gym-Log.

Lädt die echte index.html in Chrome headless, hängt die Prüfungen unten an und
liest das Ergebnis aus dem DOM. Node ist auf dem PC nicht installiert, deshalb
der Umweg über den Browser — der hat den Vorteil, dass DOM und Formular echt
sind statt nachgebaut. Gleicher Aufbau wie `pruefungen.py` in angel-log.

    python pruefungen.py

⚠️ Gym-Log hatte bis zum 22.08.2026 **null** Prüfungen, Angel-Log 700. Die sechs
Fehler vom 05.08.2026 (falscher Satz in der Datenschutzerklärung, Gewichtseinträge
mit falschem Datum, stehenbleibender Pausen-Timer, Überlauf bei 320 px, falsches
Übungsbild, falsch geratener Trainingstag) sind alle erst beim Benutzen aufgefallen.
Die Prüfungen unten sind entlang genau dieser Fehler gebaut, nicht entlang dessen,
was sich leicht prüfen lässt.
"""
import subprocess, re, pathlib, shutil, sys, os, json

SRC  = pathlib.Path(__file__).resolve().parent
WORK = SRC / '.testrun'
# Windows und Linux, damit der Lauf auch auf dem Laptop nicht sofort abbricht.
CHROME = os.environ.get('CHROME') or next((c for c in [
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe'),
    '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium',
] if pathlib.Path(c).exists()), None)
if not CHROME:
    sys.exit('Chrome/Chromium nicht gefunden — Pfad in pruefungen.py ergaenzen oder '
             'CHROME=/pfad/zum/browser setzen.\n'
             'Unter Linux: sudo apt install chromium-browser')

# OneDrive haelt Ordner gelegentlich fest, deshalb ueberschreiben statt loeschen.
if WORK.exists(): shutil.rmtree(WORK, ignore_errors=True)
shutil.copytree(SRC, WORK, dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('.git', '.testrun', '*.py', '*.md'))

TESTS = r"""
<script>
/* ⚠️ Der Melder steht in einem EIGENEN script-Block. Stuende er im selben wie die
   Pruefungen, wuerde ihn ein Syntaxfehler dort gar nicht erst registrieren -- und genau
   dann braucht man ihn. (Uebernommen aus angel-log, dort hat es eine Runde gekostet.) */
window.addEventListener('error', e => {
  if (document.getElementById('testout')) return;
  const pre = document.createElement('pre');
  pre.id = 'testout';
  pre.textContent = 'ABBRUCH ausserhalb einer Pruefung: ' + e.message
    + ' (Zeile ' + e.lineno + ')\n=== 0 ok, 1 fehlgeschlagen ===';
  document.body.appendChild(pre);
});
/* ➡️ 30.11.2026 (v0.133): auch der Abbruch INNERHALB der async-Pruefungsfunktion. Ein Fehler
   dort ausserhalb von t() ist ein abgelehntes Versprechen, kein 'error' -- vorher endete der
   Lauf dann still mit „Kein Ergebnis". */
window.addEventListener('unhandledrejection', e => {
  if (document.getElementById('testout')) return;
  const pre = document.createElement('pre');
  pre.id = 'testout';
  const g = e.reason || {};
  pre.textContent = 'ABBRUCH zwischen den Pruefungen: ' + (g.message || g)
    + (g.stack ? ' | ' + String(g.stack).split('\n').slice(0, 3).join(' | ') : '')
    + '\n=== 0 ok, 1 fehlgeschlagen ===';
  document.body.appendChild(pre);
});
</script>
<script>
(async function(){
  const out = [];
  let ok = 0, bad = 0;
  const t = (name, fn) => {
    try { const r = fn(); if (r === true) { ok++; out.push('OK   ' + name); }
          else { bad++; out.push('FAIL ' + name + '  -> ' + r); } }
    catch (e) { bad++; out.push('ERR  ' + name + '  -> ' + e.message); }
  };
  /* ⚠️ Seit dem 27.08.2026 gibt es Pruefungen, die warten muessen: der Packer fuer den
     Plan-Link (`CompressionStream`) arbeitet asynchron, und `t()` haette nur ein
     "[object Promise]" gemeldet -- also einen gruenen Haken auf nichts. `tA` wartet
     wirklich ab; der Lauf drumherum ist deshalb `async`. */
  /* v0.158: die App bringt keinen Beispielplan mehr mit. Die Pruefungen (Teilen-Link u. a.) brauchen einen aktuellen
     Plan mit Inhalt, darum steht er jetzt hier -- derselbe wie der fruehere Beispielplan. */
  if(!programs.length){
    const mk = (n,d,ex) => ({id:uid(), name:n, day:d, exercises:ex.map(([a,s,r]) => ({id:uid(), name:a, sets:s, reps:r}))});
    programs = [neuerPlan('Mein Plan', [
      mk('Push',0,[['Bankdrücken',4,8],['Schulterdrücken',3,10],['Trizeps-Drücken',3,12]]),
      mk('Pull',2,[['Klimmzüge',4,8],['Rudern',4,10],['Bizeps-Curls',3,12]]),
      mk('Beine',4,[['Kniebeuge',4,8],['Beinpresse',3,12],['Wadenheben',4,15]])])];
    bindPlans(); save();
  }
  const tA = async (name, fn) => {
    try { const r = await fn(); if (r === true) { ok++; out.push('OK   ' + name); }
          else { bad++; out.push('FAIL ' + name + '  -> ' + r); } }
    catch (e) { bad++; out.push('ERR  ' + name + '  -> ' + e.message); }
  };
  const eq = (a, b) => a === b ? true : (JSON.stringify(a) + ' != ' + JSON.stringify(b));
  /* Festgenagelt am 27.08.2026, als der Plan-Link auf Nummern umgestellt wurde. Diese drei
     Werte stehen hier als Zahl und nicht als Rechnung - eine Pruefung, die ihren Sollwert
     aus dem Pruefling ableitet, prueft nichts. */
  /* 01.12.2026 (v0.138): 28 Uebungen der Fehl-Liste hinten angehaengt, 672 -> 700. Die ersten 672
     stehen unveraendert ('YTWL-Übung' ist weiter Nr. 671). */
  const LIB_LAENGE  = 700;
  const LIB_ERSTER  = 'Bankdrücken';
  const LIB_LETZTER = 'SkiErg';

  // Der Zustand der App wird von einigen Pruefungen umgebogen. Am Ende zurueck,
  // damit die Reihenfolge der Pruefungen egal bleibt.
  const SICHER = { sessions: sessions, profile: profile, settings: settings };

  // ================================================================ XP und Level
  // Das Level steuert Rang, Brock-Bild und freigeschaltete Designs. Rechnet es
  // falsch, ist die halbe App falsch — und zwar unauffaellig.
  t('Level 1 bei 0 XP',            () => eq(levelFromXP(0).level, 1));
  t('Level 1 braucht 100 XP',      () => eq(levelFromXP(0).need, 100));
  t('0 XP: nichts im Level drin',  () => eq(levelFromXP(0).into, 0));
  t('xpForLevel(1) ist 0',         () => eq(xpForLevel(1), 0));
  t('xpForLevel(2) ist 100',       () => eq(xpForLevel(2), 100));
  t('xpForLevel(3) ist 250',       () => eq(xpForLevel(3), 250));
  /* ➡️ 16.09.2026, Kurve erschwert (Karls Ansage „die Level erschweren … your call"):
     +50 je Level, ab Level 10 +70, ab 25 +100, ab 50 +150. Vorher: +40/+50/+60/+100.
     ⚠️ Diese neun Zahlen standen vorher genauso da, nur mit den alten Werten. Sie sind
     einzeln ausgerechnet und nicht aus der Funktion abgeleitet -- eine Pruefung, die
     `xpLevelPlus()` noch einmal nachrechnet, gruesst nur sich selbst. */
  t('Kurve: bis Level 10 sind es 2.700', () => eq(xpForLevel(10), 2700));
  t('Kurve: Level 10 -> 11 kostet 570 (+70)', () => eq(levelFromXP(xpForLevel(10)).need, 570));
  t('Kurve: Level 9 -> 10 kostet 500 (+50)',  () => eq(levelFromXP(xpForLevel(9)).need, 500));
  t('Kurve: Level 25 -> 26 kostet 1.650 (+100)', () => eq(levelFromXP(xpForLevel(25)).need, 1650));
  t('Kurve: Level 24 -> 25 kostet 1.550 (+70)', () => eq(levelFromXP(xpForLevel(24)).need, 1550));
  t('Kurve: Level 50 -> 51 kostet 4.200 (+150)', () => eq(levelFromXP(xpForLevel(50)).need, 4200));
  t('Kurve: Level 49 -> 50 kostet 4.050 (+100)', () => eq(levelFromXP(xpForLevel(49)).need, 4050));
  t('Gigachad (Level 50) braucht 89.850 XP', () => eq(xpForLevel(50), 89850));
  t('Hin und zurueck: Level 1..80', () => {
    for (let l = 1; l <= 80; l++)
      if (levelFromXP(xpForLevel(l)).level !== l) return 'Level ' + l + ' -> ' + levelFromXP(xpForLevel(l)).level;
    return true;
  });
  t('Ein XP zu wenig = ein Level tiefer', () => {
    for (let l = 2; l <= 80; l++)
      if (levelFromXP(xpForLevel(l) - 1).level !== l - 1) return 'Level ' + l;
    return true;
  });
  t('Rest bleibt unter der Schwelle', () => {
    for (let xp = 0; xp < 20000; xp += 37) {
      const r = levelFromXP(xp);
      if (r.into < 0 || r.into >= r.need) return 'bei ' + xp + ': ' + r.into + '/' + r.need;
    }
    return true;
  });
  t('Negative XP haengen nicht',   () => eq(levelFromXP(-50).level, 1));
  t('Level steigt nie rueckwaerts', () => {
    let vor = 0;
    for (let xp = 0; xp < 50000; xp += 101) {
      const l = levelFromXP(xp).level;
      if (l < vor) return 'bei ' + xp;
      vor = l;
    }
    return true;
  });

  // ================================================================ Raenge
  t('Level 1 ist Couch-Potato',    () => eq(rankForLevel(1).name, 'Couch-Potato'));
  t('Level 2 noch Couch-Potato',   () => eq(rankForLevel(2).name, 'Couch-Potato'));
  t('Level 3 ist Noob',            () => eq(rankForLevel(3).name, 'Noob'));
  // ➡️ 14.09.2026, Karls Ansage zu den oberen Raengen.
  t('Beast-Mode ab Level 30', () => eq(rankForLevel(30).name, 'Beast-Mode') === true && rankForLevel(29).name !== 'Beast-Mode' || 'Level 29/30: ' + rankForLevel(29).name + '/' + rankForLevel(30).name);
  t('Gym-Legend ab Level 40', () => eq(rankForLevel(40).name, 'Gym-Legend') === true && rankForLevel(39).name === 'Beast-Mode' || 'Level 39/40: ' + rankForLevel(39).name + '/' + rankForLevel(40).name);
  t('Level 50 ist Gigachad',       () => eq(rankForLevel(50).name, 'Gigachad'));
  t('Level 49 ist noch nicht Gigachad', () => rankForLevel(49).name !== 'Gigachad' || 'zu frueh');
  t('Level 999 bleibt Gigachad',   () => eq(rankForLevel(999).name, 'Gigachad'));
  t('Level 0 faellt nicht durch',  () => !!rankForLevel(0) || 'nichts zurueck');
  t('RANKS stehen aufsteigend', () => {
    for (let i = 1; i < RANKS.length; i++)
      if (RANKS[i].min <= RANKS[i-1].min) return 'Platz ' + i + ' bricht die Reihenfolge';
    return true;
  });
  t('Rang steigt nie rueckwaerts', () => {
    let vor = -1;
    for (let l = 1; l <= 60; l++) {
      const m = rankForLevel(l).min;
      if (m < vor) return 'bei Level ' + l;
      vor = m;
    }
    return true;
  });
  t('Jeder Rang hat ein Brock-Bild', () =>
    RANKS.every(r => typeof r.img === 'string' && /^brock-\d\.png$/.test(r.img))
      || RANKS.filter(r => !/^brock-\d\.png$/.test(r.img || '')).map(r => r.name).join(', '));
  t('Kein Brock-Bild doppelt', () =>
    new Set(RANKS.map(r => r.img)).size === RANKS.length || 'ein Bild kommt zweimal vor');
  t('naechster Rang nach Level 1 ist Noob', () => eq(nextRank(1).name, 'Noob'));
  t('Ueber dem letzten Rang: kein naechster', () => eq(nextRank(50), null));
  t('nextRank liegt immer ueber dem Level', () => {
    for (let l = 1; l < 50; l++) { const n = nextRank(l); if (!n || n.min <= l) return 'Level ' + l; }
    return true;
  });

  // ================================================================ Designs
  // ⚠️ Ein Rang, der ein Design freischaltet, das es nicht gibt, faellt sonst nur
  // demjenigen auf, der den Rang erreicht — also fruehestens nach Wochen.
  t('Jedes freigeschaltete Design gibt es auch', () => {
    const fehlen = RANKS.filter(r => r.unlock && !THEMES[r.unlock]).map(r => r.name + '->' + r.unlock);
    return fehlen.length ? fehlen.join(', ') : true;
  });
  // ➡️ v0.130: Schwarz-Orange ist als drittes freies Design dazugekommen (Karls Wahl).
  t('Level 1: nur die freien Designs (Dunkel, Hell, Schwarz-Orange)', () => {
    settings.devUnlockAll = false;
    return eq([...unlockedThemes(1)].sort().join(','), 'dark,light,orange');
  });
  t('Level 10 schaltet midnight frei', () => unlockedThemes(10).has('midnight') || 'fehlt');
  t('Level 9 hat midnight noch nicht',  () => !unlockedThemes(9).has('midnight') || 'zu frueh da');
  t('Level 50 hat alle Freischaltungen', () => {
    const s = unlockedThemes(50);
    const fehlen = RANKS.filter(r => r.unlock && !s.has(r.unlock)).map(r => r.unlock);
    return fehlen.length ? fehlen.join(', ') : true;
  });
  t('devUnlockAll gibt wirklich alle', () => {
    settings.devUnlockAll = true;
    const s = unlockedThemes(1);
    settings.devUnlockAll = false;
    return Object.keys(THEMES).every(k => s.has(k)) || 'nicht alle';
  });
  t('Jedes Design hat die noetigen Farben', () => {
    const noetig = ['--bg','--card','--txt','--accent','--ok','--danger'];
    for (const [k, v] of Object.entries(THEMES)) {
      if (!v.vars) return k + ' hat keine vars';
      const f = noetig.filter(n => !(n in v.vars));
      if (f.length) return k + ' fehlt ' + f.join(',');
    }
    return true;
  });

  // ================================================================ Uebungsbilder
  // Regression zum 05.08.2026: "ein falsches Uebungsbild". Und zum Nachziehen von
  // guessMove, wo frueher jede unbekannte Uebung Bizeps-Curls zeigte.
  t('Jede EXMOVE-Bewegung gibt es als Bild', () => {
    const fehlen = [...new Set(Object.values(EXMOVE))].filter(m => !EXANIM[m]);
    return fehlen.length ? fehlen.join(', ') : true;
  });
  t('Unbekannte Uebung wird zur neutralen Hantel', () => eq(guessMove('Wurstsalat schleppen'), 'dumbbell'));
  t('Leerer Name wird zur neutralen Hantel',       () => eq(guessMove(''), 'dumbbell'));
  t('guessMove vertraegt null',                    () => eq(guessMove(null), 'dumbbell'));
  t('Bankdruecken ist Flachbank',   () => eq(guessMove('Bankdrücken'), 'press_flat'));
  t('Schraegbank ist nicht Flachbank', () => eq(guessMove('Schrägbankdrücken'), 'press_inc'));
  t('Klimmzug ist pullup',          () => eq(guessMove('Klimmzüge'), 'pullup'));
  t('Kniebeuge ist squat',          () => eq(guessMove('Kniebeuge'), 'squat'));
  t('Wadenheben ist calf',          () => eq(guessMove('Wadenheben stehend'), 'calf'));
  t('Kreuzheben ist deadlift',      () => eq(guessMove('Kreuzheben'), 'deadlift'));
  t('guessIcon: Kniebeuge sind Beine', () => eq(guessIcon('Kniebeuge'), 'legs'));
  t('guessIcon: leer gibt dumbbell',   () => eq(guessIcon(''), 'dumbbell'));
  t('guessIcon: Laufband ist cardio',  () => eq(guessIcon('Laufband'), 'cardio'));
  t('Jede geratene Bewegung gibt es als Bild', () => {
    const proben = ['Bankdrücken','Klimmzüge','Kniebeuge','Seilspringen','Plank','Russian Twists',
                    'Hammer-Curls','Beinpresse','Hip Thrust','Fahrrad','Sprints','Irgendwas'];
    const fehlen = proben.filter(p => !EXANIM[guessMove(p)]);
    return fehlen.length ? fehlen.join(', ') : true;
  });

  // ================================================================ Uebungsnamen der Plaene
  // ⚠️ Ein Tippfehler in DAYPOOL faellt sonst NIE auf: die Uebung heisst dann nur
  // anders und bekommt still das geratene statt des hinterlegten Bildes.
  t('Jede Uebung aus DAYPOOL steht in EXMOVE', () => {
    const alle = [...new Set([].concat(...Object.values(DAYPOOL)))];
    const fehlen = alle.filter(n => !EXMOVE[n]);
    return fehlen.length ? fehlen.join(' | ') : true;
  });
  t('Jede Uebung aus FAVPOOL steht in EXMOVE', () => {
    const alle = [...new Set([].concat(...Object.values(FAVPOOL)))];
    const fehlen = alle.filter(n => !EXMOVE[n]);
    return fehlen.length ? fehlen.join(' | ') : true;
  });
  t('Kein DAYPOOL-Tag ist leer', () => {
    const leer = Object.keys(DAYPOOL).filter(k => !DAYPOOL[k] || !DAYPOOL[k].length);
    return leer.length ? leer.join(', ') : true;
  });

  // ================================================================ Splits und Trainingstage
  // Regression zum 05.08.2026: "ein falsch geratener Trainingstag".
  t('todayIdx: Montag ist 0', () => {
    // 24.08.2026 ist ein Montag.
    const d = new Date(2026, 7, 24);
    return eq((d.getDay() + 6) % 7, 0);
  });
  t('todayIdx: Sonntag ist 6', () => {
    const d = new Date(2026, 7, 23);   // Sonntag
    return eq((d.getDay() + 6) % 7, 6);
  });
  t('todayIdx liegt immer in 0..6', () => {
    const i = todayIdx();
    return (i >= 0 && i <= 6) || ('ist ' + i);
  });
  t('Jeder Split hat so viele Tage wie sein Name sagt', () => {
    for (const [n, tage] of Object.entries(SPLITS))
      if (tage.length !== +n) return n + ' hat ' + tage.length + ' Tage';
    return true;
  });
  t('Jeder Split-Tag hat einen Uebungs-Vorrat', () => {
    const fehlen = [];
    for (const tage of Object.values(SPLITS))
      for (const [, key] of tage) if (!DAYPOOL[key]) fehlen.push(key);
    return fehlen.length ? fehlen.join(', ') : true;
  });
  t('Kein Split-Tag heisst zweimal gleich', () => {
    for (const [n, tage] of Object.entries(SPLITS))
      if (new Set(tage.map(x => x[1])).size !== tage.length) return 'Split ' + n;
    return true;
  });
  t('DAYGROUPS kennt nur echte Tage', () => {
    const fehlen = Object.keys(DAYGROUPS).filter(k => !DAYPOOL[k]);
    return fehlen.length ? fehlen.join(', ') : true;
  });
  t('DAYGROUPS zeigt nur auf echte Lieblings-Gruppen', () => {
    const fehlen = [];
    for (const [k, gr] of Object.entries(DAYGROUPS))
      for (const g of gr) if (!FAVPOOL[g]) fehlen.push(k + '->' + g);
    return fehlen.length ? fehlen.join(', ') : true;
  });
  t('Ruecken landet nicht bei den Beinen', () => eq((DAYGROUPS.back || []).join(','), 'pull'));
  t('Jeder Split-Tag hat eine Lieblings-Zuordnung', () => {
    const alle = [...new Set([].concat(...Object.values(SPLITS)).map(x => x[1]))];
    const fehlen = alle.filter(k => !DAYGROUPS[k]);
    return fehlen.length ? fehlen.join(', ') : true;
  });

  // ================================================================ Zeiten
  t('Uhr bei 0',              () => eq(fmtClock(0), '0:00'));
  t('Uhr bei 59 s',           () => eq(fmtClock(59000), '0:59'));
  t('Uhr bei 1 min',          () => eq(fmtClock(60000), '1:00'));
  t('Uhr bei 1 h',            () => eq(fmtClock(3600000), '1:00:00'));
  t('Uhr bei 1 h 2 min 3 s',  () => eq(fmtClock(3723000), '1:02:03'));
  t('Uhr wird nie negativ',   () => eq(fmtClock(-9999), '0:00'));
  t('Dauer 0 gibt nichts',    () => eq(fmtDauer(0), null));
  t('Dauer negativ gibt nichts', () => eq(fmtDauer(-1), null));
  t('Dauer 59 s wird 1 min',  () => eq(fmtDauer(59000), '1 min'));
  t('Dauer 1 h',              () => eq(fmtDauer(3600000), '1 h 00 min'));
  t('Dauer 1 h 1 min',        () => eq(fmtDauer(3660000), '1 h 01 min'));
  t('Dauer 90 min',           () => eq(fmtDauer(5400000), '1 h 30 min'));

  // ================================================================ Gewicht formatieren
  t('2,5 kg mit Komma',       () => eq(fmtKg(2.5), '2,5'));
  t('Ganze Zahl ohne Komma',  () => eq(fmtKg(100), '100'));
  t('Auf eine Stelle gerundet', () => eq(fmtKg(2.55), '2,6'));
  t('Null ist 0',             () => eq(fmtKg(0), '0'));

  // ================================================================ Aufwaermsaetze
  // Sie duerfen NIRGENDS mitzaehlen — sonst zieht der leichte erste Satz die
  // Steigerungsregel nach unten und es gibt nie mehr Gewicht.
  const SATZE = [
    {warm:true,  done:true, weight:20, reps:15},
    {warm:false, done:true, weight:60, reps:10},
    {warm:false, done:true, weight:60, reps:8},
    {warm:false, done:false, weight:60, reps:0}
  ];
  const EINTRAG = [{name:'Bankdrücken', sets:SATZE}];
  t('arbeit wirft Aufwaermsaetze raus', () => eq(arbeit(SATZE).length, 3));
  t('arbeit vertraegt nichts',          () => eq(arbeit(null).length, 0));
  t('Volumen ohne Aufwaermsatz',        () => eq(volume(EINTRAG), 60*10 + 60*8));
  t('Nur abgehakte Saetze zaehlen',     () => eq(doneSets(EINTRAG), 2));
  t('Volumen leerer Liste ist 0',       () => eq(volume([]), 0));
  t('Volumen ohne Gewicht ist 0',       () => eq(volume([{sets:[{done:true, reps:10}]}]), 0));
  t('XP einer Einheit', () => eq(sessXP(EINTRAG), 2*10 + 40 + Math.floor(1080/1000)*20));

  // ================================================================ Steigerung
  /* ⚠️ `soll` mitgeben, sonst baut die Pruefung einen Zustand, den die App gar nicht
     erzeugen kann: eine gespeicherte Einheit enthaelt NUR abgehakte Saetze (finishWorkout
     filtert). Am 27.08.2026 hat genau das eine Pruefung gruen gehalten, deren Zweig in der
     App unerreichbar war. Ohne Angabe entspricht `soll` der Zahl der uebergebenen Saetze. */
  const machEinheit = (satzListe, soll) => ([{ date: Date.now(), entries: [{ name:'Bankdrücken',
    soll: (soll != null ? soll : satzListe.filter(x => !x.warm).length), sets: satzListe }] }]);
  t('Alles abgehakt und drueber -> mehr Gewicht', () => {
    sessions = machEinheit([{warm:false,done:true,weight:60,reps:15},{warm:false,done:true,weight:60,reps:15}]);
    const s = suggest('Bankdrücken', null);
    return (s && s.up === true && s.w === 62.5) || JSON.stringify(s);
  });
  /* 🔴 So sieht der Fall in der App wirklich aus: zwei Saetze standen da (`soll:2`),
     einer wurde gemacht -- der andere ist gar nicht erst gespeichert. Vorher stand hier ein
     nicht abgehakter Satz IN der Einheit, und den gibt es dort nie. */
  t('Nicht alle geplanten Saetze gemacht -> gleiches Gewicht', () => {
    sessions = machEinheit([{warm:false,done:true,weight:60,reps:15}], 2);
    const s = suggest('Bankdrücken', null);
    return (s && s.up === false && s.w === 60) || JSON.stringify(s);
  });
  t('Der Text nennt geschafft und geplant', () => {
    sessions = machEinheit([{warm:false,done:true,weight:60,reps:15}], 3);
    const s = suggest('Bankdrücken', null);
    return (s && /1 von 3 Sätzen/.test(s.text)) || (s && s.text) || 'kein Vorschlag';
  });
  // ⚠️ Alte Einheiten haben kein `soll`. Fuer die muss es beim alten Verhalten bleiben,
  // sonst bremst eine geratene Sollzahl einen Vorschlag aus, den es nie gab.
  t('Ohne soll bleibt es beim alten Verhalten', () => {
    sessions = [{ date: Date.now(), entries: [{ name:'Bankdrücken',
      sets:[{warm:false,done:true,weight:60,reps:15},{warm:false,done:true,weight:60,reps:15}] }] }];
    const s = suggest('Bankdrücken', null);
    return (s && s.up === true) || JSON.stringify(s);
  });
  // Aufwaermsaetze zaehlen nicht in die Sollzahl - sie sind auch sonst nirgends Teil der Rechnung.
  t('Der Aufwaermsatz zaehlt nicht ins Soll', () => {
    sessions = machEinheit([{warm:true,done:true,weight:40,reps:10},
                            {warm:false,done:true,weight:60,reps:15},
                            {warm:false,done:true,weight:60,reps:15}]);
    const s = suggest('Bankdrücken', null);
    return (s && s.up === true) || JSON.stringify(s);
  });
  /* v0.161, Karl: „bei zb 6-10 bei 10 hoch" -- am Ende des Bereichs, nicht erst darueber. */
  t('Ende des Bereichs geschafft -> mehr Gewicht, einer darunter -> noch nicht', () => {
    for (const [vol, oben] of [['low',10],['high',12],['8-14',14]]) {
      const mit = n => { sessions = machEinheit([{warm:false,done:true,weight:60,reps:n},{warm:false,done:true,weight:60,reps:n}]);
        return suggest('Bankdrücken', {name:'Bankdrücken', vol}); };
      if (mit(oben).up !== true) return vol + ': bei ' + oben + ' kein Vorschlag';
      if (mit(oben-1).up !== false) return vol + ': schon bei ' + (oben-1);
    }
    return true;
  });
  t('Plank laeuft in Sekunden und zaehlt nicht ins Volumen', () =>
    (exLabel({name:'Plank',vol:'high'}) === '30–60 s' && exLabel({name:'Plank Shoulder Taps',vol:'high'}) === '8–12'
     && volume([{name:'Plank', sets:[{done:true,weight:10,reps:60}]}]) === 0) || exLabel({name:'Plank',vol:'high'}));
  t('Der schwaechste Satz entscheidet', () => {
    sessions = machEinheit([{warm:false,done:true,weight:60,reps:20},{warm:false,done:true,weight:60,reps:9}]);
    const s = suggest('Bankdrücken', null);
    return (s && s.up === false) || JSON.stringify(s);
  });
  t('Aufwaermsatz zieht die Steigerung nicht runter', () => {
    sessions = machEinheit([{warm:true,done:true,weight:20,reps:5},
                            {warm:false,done:true,weight:60,reps:15},{warm:false,done:true,weight:60,reps:15}]);
    const s = suggest('Bankdrücken', null);
    return (s && s.up === true) || JSON.stringify(s);
  });
  t('Ohne Vorgeschichte kein Vorschlag', () => {
    sessions = [];
    return eq(suggest('Bankdrücken', null), null);
  });
  t('Grosse Uebung steigt in 5er-Schritten',  () => eq(stepFor('Kniebeuge'), 5));
  t('Kleine Uebung steigt in 2,5er-Schritten', () => eq(stepFor('Bizeps-Curls (LH)'), 2.5));
  t('stepFor vertraegt leer',                  () => eq(stepFor(''), 2.5));
  t('Wenig Volumen: Grenze 10',  () => { profile.vol='low';  return eq(repGoal(null), 10); });
  t('Mittleres Volumen: Grenze 12', () => { profile.vol='high'; return eq(repGoal(null), 12); });

  // ================================================================ Aufwaermgewicht
  t('Aufwaermen mit 70 % von 100 kg', () => eq(warmKg(100), 70));
  t('Ohne Gewicht kein Aufwaermgewicht', () => eq(warmKg(0), ''));
  t('Aufwaermen ist nie schwerer als der Satz', () => {
    for (let w = 1; w <= 200; w += 0.5) {
      const v = warmKg(w);
      if (v !== '' && v > w) return v + ' kg Aufwaermen bei ' + w + ' kg Arbeitsgewicht';
    }
    return true;
  });

  // ================================================================ Koerpergewicht
  // Regression zum 05.08.2026: "Gewichtseintraege mit falschem Datum".
  t('Zweimal am selben Tag ueberschreibt', () => {
    profile.weights = [];
    addWeight(80); addWeight(81);
    return (profile.weights.length === 1 && profile.weights[0].kg === 81)
      || JSON.stringify(profile.weights);
  });
  t('Gestern bleibt neben heute stehen', () => {
    profile.weights = [{date: Date.now() - 864e5, kg: 79}];
    addWeight(80);
    return eq(profile.weights.length, 2);
  });
  t('Auf 100 g gerundet', () => {
    profile.weights = []; addWeight(80.44);
    return eq(profile.weights[0].kg, 80.4);
  });
  t('Null wird abgelehnt',      () => eq(addWeight(0), false));
  t('Negativ wird abgelehnt',   () => eq(addWeight(-5), false));
  t('Ueber 500 kg abgelehnt',   () => eq(addWeight(501), false));
  t('Buchstaben werden abgelehnt', () => eq(addWeight('schwer'), false));
  t('Liste kommt nach Datum sortiert', () => {
    const n = Date.now();
    profile.weights = [{date:n, kg:80},{date:n-2*864e5, kg:78},{date:n-864e5, kg:79}];
    return eq(weightList().map(x => x.kg).join(','), '78,79,80');
  });
  t('weightList aendert das Original nicht', () => {
    const n = Date.now();
    profile.weights = [{date:n, kg:80},{date:n-864e5, kg:79}];
    weightList();
    return eq(profile.weights[0].kg, 80);
  });
  t('Ohne Eintraege kein letztes Gewicht', () => { profile.weights = []; return eq(lastWeight(), null); });

  // ================================================================ Sichern beim Wegschalten
  /* Fehler vom 24.08.2026, gemeldet von Karl: "die eintragungen beim gewicht werden nicht
     gesyned". Die Ursache lag NICHT im Eintragen -- addWeight und save() sind seit dem
     22.08. geprueft -- sondern im Weg in die Cloud: gesendet wurde erst 2 Sekunden nach
     der letzten Aenderung. Wer sich wiegt, tippt eine Zahl und legt das Handy weg; die
     Seite friert ein, der Timer feuert nie. Bei einem Training faellt genau derselbe
     Fehler nicht auf, weil man danach noch lange in der App bleibt.
     Die Pruefungen halten die zwei Ereignisse fest, an denen jetzt sofort gesendet wird. */
  const mitFlush = (fn) => {                       // Umgebung stellen und hinterher aufraeumen
    const echtPush = window.cloudPush, echtSession = session, echtDirty = dirty;
    const rufe = [];
    window.cloudPush = (arg) => { rufe.push(arg); return Promise.resolve(true); };
    session = {user:{id:'test'}, expires_at: Date.now() + 3600e3, access_token:'x'};
    try { return fn(rufe); }
    finally { window.cloudPush = echtPush; session = echtSession; setDirty(echtDirty); }
  };
  const wegschalten = (zustand) => {               // visibilityState ist sonst schreibgeschuetzt
    const alt = Object.getOwnPropertyDescriptor(Document.prototype, 'visibilityState');
    Object.defineProperty(document, 'visibilityState', {value: zustand, configurable: true});
    document.dispatchEvent(new Event('visibilitychange'));
    delete document.visibilityState;
    if (alt) Object.defineProperty(Document.prototype, 'visibilityState', alt);
  };

  t('Wegschalten sendet sofort', () => mitFlush(rufe => {
    setDirty(true); wegschalten('hidden');
    return eq(rufe.length, 1);
  }));
  t('Beim Wegschalten mit keepalive', () => mitFlush(rufe => {
    setDirty(true); wegschalten('hidden');
    return eq(rufe[0], true);
  }));
  t('Zurueckkommen sendet nicht', () => mitFlush(rufe => {
    setDirty(true); wegschalten('visible');
    return eq(rufe.length, 0);
  }));
  t('Ohne Aenderung wird nichts gesendet', () => mitFlush(rufe => {
    setDirty(false); wegschalten('hidden');
    return eq(rufe.length, 0);
  }));
  t('Schliessen sendet sofort', () => mitFlush(rufe => {
    setDirty(true); window.dispatchEvent(new Event('pagehide'));
    return eq(rufe.length, 1);
  }));
  // Ohne Anmeldung gibt es keine Cloud -- dann waere jeder Sendeversuch ein Fehler im Log.
  t('Nicht angemeldet sendet nichts', () => {
    const echtPush = window.cloudPush, echtSession = session;
    const rufe = [];
    window.cloudPush = (arg) => { rufe.push(arg); return Promise.resolve(true); };
    session = null;
    try { flushSync(); return eq(rufe.length, 0); }
    finally { window.cloudPush = echtPush; session = echtSession; }
  });
  /* Der wartende 2-Sekunden-Timer muss weg, sonst sendet die App beim Zurueckkommen
     denselben Stand ein zweites Mal. */
  t('Der wartende Timer wird geloescht', () => mitFlush(rufe => {
    profile.weights = []; setDirty(true);
    scheduleSync();                                 // setzt den 2-Sekunden-Timer
    flushSync();
    const offen = (typeof syncT !== 'undefined');
    return offen ? eq(rufe.length, 1) : 'syncT gibt es nicht mehr';
  }));
  // Und die Kette davor: ein Gewichtseintrag muss ueberhaupt als ungesichert gelten.
  t('Gewicht eintragen macht ungesichert', () => mitFlush(() => {
    profile.weights = []; setDirty(false);
    addWeight(80);
    return eq(dirty, true);
  }));

  // ================================================================ Zusammenfuehren statt Ueberschreiben
  /* Eingebaut am 24.08.2026. Vorher schickte der Abgleich immer den ganzen Datenblock und
     beim Start galt "wer etwas Offenes hat, schiebt". Ein Geraet mit einer einzigen
     ungesicherten Aenderung holte deshalb nie -- es ueberschrieb das andere. Diese
     Pruefungen halten fest, dass die zwei Listen vereinigt und nicht ersetzt werden.
     Hier kostet ein Fehler Daten, nicht Bequemlichkeit -- deshalb ausfuehrlich. */
  const einheit = (id, date, xp) => ({id, date, xp, planName:'P', entries:[]});
  const blob = (o) => Object.assign({programs:[], plans:[], sessions:[], settings:{rest:90},
                                     profile:{xp:0, weights:[]}}, o);

  t('Einheit, die nur in der Cloud steht, kommt dazu', () => {
    const a = blob({sessions:[einheit('a', 100, 5)]});
    const b = blob({sessions:[einheit('b', 200, 7)]});
    return eq(blobsZusammen(a, b).blob.sessions.map(x=>x.id).join(','), 'a,b');
  });
  // ================================================ Erinnerungs-Schalter im Abgleich
  // 🔴 Der v45-Fehler in Reinform: alles im Profil, das nicht ausdruecklich
  // zusammengefuehrt wird, kommt von `basis` -- also vom eigenen Geraet. Eine Einstellung,
  // die am Handy ausgeschaltet wurde, kaeme am PC nie an und beim naechsten Schieben am
  // Handy zurueck.
  t('Ausgeschaltete Erinnerung wandert vom anderen Geraet herueber', () => {
    const a = blob({profile:{xp:0, weights:[], erinnerungen:{wiegen:true, essen:true, ts:100}}});
    const b = blob({profile:{xp:0, weights:[], erinnerungen:{wiegen:false, essen:true, ts:500}}});
    const e = blobsZusammen(a, b).blob.profile.erinnerungen;
    return (e && e.wiegen === false) || 'wiegen=' + (e && e.wiegen);
  });
  // ⚠️ Entschieden wird ueber den Zeitstempel, NICHT ueber "Aus gewinnt". Sonst kaeme man
  // nie wieder an, solange ein Geraet noch das alte Aus kennt.
  t('Die spaetere Entscheidung gewinnt, auch wenn sie ein Einschalten ist', () => {
    const a = blob({profile:{xp:0, weights:[], erinnerungen:{wiegen:true, essen:true, ts:900}}});
    const b = blob({profile:{xp:0, weights:[], erinnerungen:{wiegen:false, essen:false, ts:100}}});
    const e = blobsZusammen(a, b).blob.profile.erinnerungen;
    return (e && e.wiegen === true && e.essen === true) || JSON.stringify(e);
  });
  t('Ohne Schalter auf der anderen Seite bleibt der eigene stehen', () => {
    const a = blob({profile:{xp:0, weights:[], erinnerungen:{wiegen:false, essen:true, ts:300}}});
    const e = blobsZusammen(a, blob({})).blob.profile.erinnerungen;
    return (e && e.wiegen === false) || JSON.stringify(e);
  });
  // 🔴 13.09.2026: Bestenliste aus = Widerspruch nach Art. 21. Geht das Aus beim Abgleich
  // verloren, schreibt das andere Geraet Name und XP wieder fuer alle sichtbar hinein.
  t('Bestenliste aus wandert vom anderen Geraet herueber', () => {
    const a = blob({profile:{xp:0, weights:[], bestenliste:{an:true, ts:100}}});
    const b = blob({profile:{xp:0, weights:[], bestenliste:{an:false, ts:500}}});
    const e = blobsZusammen(a, b).blob.profile.bestenliste;
    return (e && e.an === false) || JSON.stringify(e);
  });
  t('Bestenliste: die spaetere Entscheidung gewinnt, auch beim Einschalten', () => {
    const a = blob({profile:{xp:0, weights:[], bestenliste:{an:true, ts:900}}});
    const b = blob({profile:{xp:0, weights:[], bestenliste:{an:false, ts:100}}});
    const e = blobsZusammen(a, b).blob.profile.bestenliste;
    return (e && e.an === true) || JSON.stringify(e);
  });

  // ================================================ Reset gewinnt (14.09.2026)
  t('Reset: juengerer Stempel auf der anderen Seite gewinnt komplett', () => {
    const a = blob({sessions:[einheit('a', 100, 5)], profile:{xp:50, weights:[{date:1, kg:80}]}});
    const b = blob({sessions:[], profile:{xp:0, weights:[], resetStand:500}});
    const z = blobsZusammen(a, b);
    return (z.blob.sessions.length === 0 && z.blob.profile.xp === 0
            && z.blob.profile.weights.length === 0 && z.resetGewinnt === true) || JSON.stringify(z);
  });
  t('Reset: juengerer Stempel auf der eigenen Seite gewinnt, nichts kommt zurueck', () => {
    const a = blob({sessions:[], profile:{xp:0, weights:[], resetStand:900}});
    const b = blob({sessions:[einheit('alt', 100, 5)], profile:{xp:50, weights:[], resetStand:100}});
    const z = blobsZusammen(a, b);
    return (z.blob.sessions.length === 0 && z.blob.profile.xp === 0 && !z.resetGewinnt) || JSON.stringify(z);
  });
  t('Reset: ein neueres Bestenlisten-Aus vom Verlierer bleibt stehen', () => {
    const a = blob({profile:{xp:50, weights:[], bestenliste:{an:false, freunde:false, ts:800}}});
    const b = blob({profile:{xp:0, weights:[], resetStand:500, bestenliste:{an:true, freunde:true, ts:0}}});
    const e = blobsZusammen(a, b).blob.profile.bestenliste;
    return (e && e.an === false && e.freunde === false) || JSON.stringify(e);
  });
  t('Reset: gleicher Stempel fuehrt ganz normal zusammen', () => {
    const a = blob({sessions:[einheit('a', 100, 5)], profile:{xp:5, weights:[], resetStand:500}});
    const b = blob({sessions:[einheit('b', 200, 7)], profile:{xp:7, weights:[], resetStand:500}});
    return eq(blobsZusammen(a, b).blob.sessions.map(x=>x.id).join(','), 'a,b');
  });

  t('Einheit, die nur lokal steht, bleibt', () => {
    const a = blob({sessions:[einheit('a', 100, 5)]});
    return eq(blobsZusammen(a, blob({})).blob.sessions.map(x=>x.id).join(','), 'a');
  });
  t('Dieselbe Einheit kommt nicht doppelt', () => {
    const a = blob({sessions:[einheit('a', 100, 5)]});
    const b = blob({sessions:[einheit('a', 100, 5)]});
    return eq(blobsZusammen(a, b).blob.sessions.length, 1);
  });
  t('Einheiten liegen aufsteigend nach Datum', () => {
    const a = blob({sessions:[einheit('spaet', 900, 1)]});
    const b = blob({sessions:[einheit('frueh', 100, 1)]});
    return eq(blobsZusammen(a, b).blob.sessions.map(x=>x.id).join(','), 'frueh,spaet');
  });
  /* XP steht gespeichert im Profil, es wird nicht aus den Einheiten gerechnet. Kommt eine
     Einheit dazu, muss ihr Punktestand mit -- sonst zeigt der Rang weniger an als der
     Verlauf darunter hergibt. */
  t('Uebernommene Einheit bringt ihre XP mit', () => {
    const a = blob({sessions:[einheit('a', 100, 5)], profile:{xp:5, weights:[]}});
    const b = blob({sessions:[einheit('b', 200, 7)]});
    return eq(blobsZusammen(a, b).blob.profile.xp, 12);
  });
  t('Schon bekannte Einheit bringt keine XP nochmal', () => {
    const a = blob({sessions:[einheit('a', 100, 5)], profile:{xp:5, weights:[]}});
    const b = blob({sessions:[einheit('a', 100, 5)]});
    return eq(blobsZusammen(a, b).blob.profile.xp, 5);
  });
  t('Alte Einheit ohne xp zaehlt 0', () => {
    const a = blob({profile:{xp:10, weights:[]}});
    const b = blob({sessions:[{id:'alt', date:50, planName:'P', entries:[]}]});
    return eq(blobsZusammen(a, b).blob.profile.xp, 10);
  });

  // ---- Gewichtskurve: ein Eintrag je Tag, dieselbe Regel wie addWeight() ----
  t('Gewicht von zwei Tagen bleibt vollstaendig', () => {
    const heute = Date.now(), gestern = heute - 864e5;
    const a = blob({profile:{xp:0, weights:[{date:gestern, kg:79}]}});
    const b = blob({profile:{xp:0, weights:[{date:heute,   kg:80}]}});
    return eq(blobsZusammen(a, b).blob.profile.weights.map(x=>x.kg).join(','), '79,80');
  });
  t('Gleicher Tag: der spaetere Wert gewinnt', () => {
    const frueh = new Date(2026,7,24,7,0).getTime(), spaet = new Date(2026,7,24,21,0).getTime();
    const a = blob({profile:{xp:0, weights:[{date:frueh, kg:80}]}});
    const b = blob({profile:{xp:0, weights:[{date:spaet, kg:81}]}});
    const w = blobsZusammen(a, b).blob.profile.weights;
    return (w.length === 1 && w[0].kg === 81) || JSON.stringify(w);
  });
  t('Gewicht kommt sortiert zurueck', () => {
    const n = Date.now();
    const a = blob({profile:{xp:0, weights:[{date:n, kg:80}]}});
    const b = blob({profile:{xp:0, weights:[{date:n-2*864e5, kg:78},{date:n-864e5, kg:79}]}});
    return eq(blobsZusammen(a, b).blob.profile.weights.map(x=>x.kg).join(','), '78,79,80');
  });
  t('Unsinnige Gewichtswerte fliegen raus', () => {
    const a = blob({profile:{xp:0, weights:[]}});
    const b = blob({profile:{xp:0, weights:[{date:Date.now(), kg:0}]}});
    return eq(blobsZusammen(a, b).blob.profile.weights.length, 0);
  });

  // ================================================================ Grabsteine (06.09.2026)
  /* 🔴 Der Fund vom 03.09.2026, in Reinform: `vereinige()` liest eine Kennung, die auf
     einer Seite FEHLT, als *neu* -- nicht als *geloescht*. Karl loescht einen falsch
     eingetragenen Snack, macht zwei Tage spaeter das andere Geraet auf, und der Snack
     steht wieder da, mit demselben Zeitstempel.
     ⚠️ Diese Pruefungen sind entlang der vier Listen mit Loeschknopf gebaut, nicht
     entlang dessen, was sich leicht pruefen laesst. Alle vier hatten den Fehler. */
  const mitGrab = (o, g) => { const x = blob(o); x.profile.geloescht = g; return x; };
  const jetzt   = Date.now();
  const tage    = n => jetzt - n*86400000;

  t('Begrabene Mahlzeit kommt nicht zurueck', () => {
    const a = mitGrab({profile:{xp:0, weights:[], kcal:{foods:[], meals:[]}}},
                      {meals:{'m1': jetzt}});
    const b = blob({profile:{xp:0, weights:[], kcal:{foods:[], meals:[{id:'m1', kcal:250}]}}});
    return eq(blobsZusammen(a, b).blob.profile.kcal.meals.length, 0);
  });
  t('Begrabene Einheit kommt nicht zurueck', () => {
    const a = mitGrab({sessions:[]}, {sessions:{'a': jetzt}});
    const b = blob({sessions:[einheit('a', 100, 5)]});
    return eq(blobsZusammen(a, b).blob.sessions.length, 0);
  });
  t('Begrabenes eigenes Lebensmittel kommt nicht zurueck', () => {
    const a = mitGrab({profile:{xp:0, weights:[], kcal:{foods:[], meals:[]}}},
                      {foods:{'f1': jetzt}});
    const b = blob({profile:{xp:0, weights:[], kcal:{foods:[{id:'f1', name:'Skyr'}], meals:[]}}});
    return eq(blobsZusammen(a, b).blob.profile.kcal.foods.length, 0);
  });
  t('Begrabenes Gewicht kommt nicht zurueck', () => {
    const ts = jetzt - 3*864e5;
    const a = mitGrab({profile:{xp:0, weights:[]}}, {weights:{}});
    a.profile.geloescht.weights[String(ts)] = jetzt;
    const b = blob({profile:{xp:0, weights:[{date:ts, kg:80}]}});
    return eq(blobsZusammen(a, b).blob.profile.weights.length, 0);
  });

  /* ⚠️ Die andere Richtung, und die ist die wichtigere: hat das ANDERE Geraet geloescht,
     muss der eigene Stand hergeben. Ohne das stuende der Eintrag weiter in `basis`,
     `vereinige()` saehe die Kennung als bekannt an -- und der Filter liefe ins Leere. */
  t('Was die andere Seite begraben hat, faellt auch aus dem eigenen Stand', () => {
    const a = blob({profile:{xp:0, weights:[], kcal:{foods:[], meals:[{id:'m1', kcal:250}]}}});
    const b = mitGrab({profile:{xp:0, weights:[], kcal:{foods:[], meals:[]}}},
                      {meals:{'m1': jetzt}});
    return eq(blobsZusammen(a, b).blob.profile.kcal.meals.length, 0);
  });
  t('Auch eine eigene Einheit faellt, wenn die andere Seite sie begraben hat', () => {
    const a = blob({sessions:[einheit('a', 100, 5)]});
    const b = mitGrab({sessions:[]}, {sessions:{'a': jetzt}});
    return eq(blobsZusammen(a, b).blob.sessions.length, 0);
  });

  /* Die Grabsteine muessen selbst ueber den Abgleich wandern -- sonst weiss das Geraet,
     das gleich schiebt, nichts von der Beerdigung und schickt den Eintrag zurueck. */
  t('Grabsteine beider Seiten wandern mit', () => {
    const a = mitGrab({sessions:[]}, {sessions:{'a': jetzt}});
    const b = mitGrab({sessions:[]}, {sessions:{'b': jetzt}});
    const g = blobsZusammen(a, b).blob.profile.geloescht;
    // ⚠️ Doppeltes Nicht: ohne das kaeme der Zeitstempel zurueck, nicht `true` --
    // und der Melder oben verlangt genau `true`.
    return !!(g && g.sessions && g.sessions.a && g.sessions.b) || JSON.stringify(g);
  });
  t('Beim selben Grabstein gilt der spaetere Zeitpunkt', () => {
    const frueher = jetzt - 60000, spaeter = jetzt - 1000;
    const a = mitGrab({sessions:[]}, {sessions:{'a': frueher}});
    const b = mitGrab({sessions:[]}, {sessions:{'a': spaeter}});
    return eq(blobsZusammen(a, b).blob.profile.geloescht.sessions.a, spaeter);
  });

  /* Ohne Verfall waechst die Liste ewig. Ein Grabstein von vor einem Jahr schuetzt auch
     nichts mehr: der Eintrag, den er meinte, ist auf jedem Geraet laengst weg. */
  t('Ein abgelaufener Grabstein haelt nichts mehr auf', () => {
    const a = mitGrab({sessions:[]}, {sessions:{'a': tage(91)}});
    const b = blob({sessions:[einheit('a', 100, 5)]});
    return eq(blobsZusammen(a, b).blob.sessions.length, 1);
  });
  t('Ein Grabstein von gestern haelt noch auf', () => {
    const a = mitGrab({sessions:[]}, {sessions:{'a': tage(1)}});
    const b = blob({sessions:[einheit('a', 100, 5)]});
    return eq(blobsZusammen(a, b).blob.sessions.length, 0);
  });
  t('Abgelaufene Grabsteine werden ausgemistet', () => {
    const g = grabsteineAufraeumen({sessions:{alt: tage(200), neu: tage(2)},
                                    meals:{}, foods:{}, weights:{}});
    return (g.sessions.alt === undefined && g.sessions.neu !== undefined)
           || JSON.stringify(g.sessions);
  });

  /* ⚠️ XP wird beim Begraben NICHT abgezogen -- Gleichlauf mit dem oertlichen Loeschen.
     🔴 Der Satz „sonst haette dasselbe Loeschen je nach Geraet zwei Folgen" stand hier bis
     zum 06.09.2026 abends und war falsch herum: die zwei Folgen gibt es, seit es Grabsteine
     gibt. Die zwei Pruefungen darunter zeigen es nebeneinander -- 5 bleibt 5, 7 kommt nie an.
     ✅ 14.09.2026: Karl hat ja gesagt, der Grabstein traegt die XP jetzt mit (Block darunter).
     Die zwei Pruefungen hier bleiben richtig: in beiden KENNT die eigene Seite die Einheit. */
  t('Eine begrabene Einheit zieht keine XP ab', () => {
    const a = mitGrab({sessions:[einheit('a', 100, 5)], profile:{xp:5, weights:[]}},
                      {sessions:{'a': jetzt}});
    return eq(blobsZusammen(a, blob({})).blob.profile.xp, 5);
  });
  t('Eine begrabene Einheit bringt auch keine XP mit', () => {
    const a = mitGrab({profile:{xp:0, weights:[]}}, {sessions:{'a': jetzt}});
    const b = blob({sessions:[einheit('a', 100, 7)]});
    return eq(blobsZusammen(a, b).blob.profile.xp, 0);
  });

  /* ================= XP gleich auf beiden Geraeten (14.09.2026) =================
     Der Fall aus dem 06.09.: das Handy legt eine Einheit an (+40), schiebt und loescht sie,
     BEVOR der PC sie je gesehen hat. Bisher: Handy 40, PC 0 -- fuer immer. Jetzt bringt der
     Grabstein seine XP mit, und nur die Seite, die die Einheit nie kannte, zaehlt sie dazu.
     ⚠️ Die Faelle unten sind entlang dessen gebaut, was DOPPELT zaehlen koennte, nicht
     entlang dessen, was fehlen koennte -- zu viel XP sieht niemand, zu wenig schon. */
  const handyMitGrab = (xp) => { const x = mitGrab({profile:{xp:xp, weights:[]}}, {sessions:{'s1': jetzt}});
                                 x.profile.geloeschtXP = {'s1': 40}; return x; };
  t('Nie gesehene, begrabene Einheit bringt ihre XP mit', () => {
    const pc = blob({profile:{xp:0, weights:[]}});
    return eq(blobsZusammen(pc, handyMitGrab(40)).blob.profile.xp, 40);
  });
  t('Kennt diese Seite die Einheit, kommen keine XP dazu', () => {
    const pc = blob({sessions:[einheit('s1', 100, 40)], profile:{xp:40, weights:[]}});
    const z = blobsZusammen(pc, handyMitGrab(40)).blob;
    return (z.profile.xp === 40 && z.sessions.length === 0) || JSON.stringify({xp:z.profile.xp, n:z.sessions.length});
  });
  t('Hat diese Seite sie selbst begraben, kommen keine XP dazu', () => {
    return eq(blobsZusammen(handyMitGrab(40), handyMitGrab(40)).blob.profile.xp, 40);
  });
  t('Zweimal abgleichen zaehlt die XP nicht doppelt', () => {
    const erst = blobsZusammen(blob({profile:{xp:0, weights:[]}}), handyMitGrab(40)).blob;
    return eq(blobsZusammen(erst, handyMitGrab(40)).blob.profile.xp, 40);
  });
  t('Beide Richtungen ergeben dieselbe Zahl', () => {
    const pc = blob({profile:{xp:0, weights:[]}});
    const hin = blobsZusammen(pc, handyMitGrab(40)).blob.profile.xp;
    const her = blobsZusammen(handyMitGrab(40), pc).blob.profile.xp;
    return (hin === 40 && her === 40) || JSON.stringify({hin, her});
  });
  t('Grabstein ohne XP-Vermerk (aeltere Fassung) bringt nichts', () => {
    const alt = mitGrab({profile:{xp:40, weights:[]}}, {sessions:{'s1': jetzt}});
    return eq(blobsZusammen(blob({profile:{xp:0, weights:[]}}), alt).blob.profile.xp, 0);
  });
  t('Der XP-Vermerk wandert mit und verfaellt mit seinem Grabstein', () => {
    const alt = mitGrab({profile:{xp:40, weights:[]}}, {sessions:{'s1': jetzt, 's2': tage(91)}});
    alt.profile.geloeschtXP = {'s1': 40, 's2': 25};
    const k = blobsZusammen(blob({profile:{xp:40, weights:[]}}), alt).blob.profile.geloeschtXP;
    return (k && k.s1 === 40 && k.s2 === undefined) || JSON.stringify(k);
  });
  // ⚠️ Die geklickte Haelfte (entsteht beim Loeschen ueberhaupt ein Vermerk?) steht weiter
  // unten bei den anderen Klick-Pruefungen -- `mitZustand` und `grabKlick` gibt es erst dort.

  // ---- Keine Regression: ohne Grabsteine laeuft alles wie vorher ----
  t('Neben einem Grabstein kommt der Rest normal dazu', () => {
    const a = mitGrab({sessions:[]}, {sessions:{'a': jetzt}});
    const b = blob({sessions:[einheit('a', 100, 5), einheit('c', 200, 3)]});
    return eq(blobsZusammen(a, b).blob.sessions.map(x=>x.id).join(','), 'c');
  });
  t('Ohne geloescht-Feld auf beiden Seiten aendert sich nichts', () => {
    const a = blob({sessions:[einheit('a', 100, 5)]});
    const b = blob({sessions:[einheit('b', 200, 7)]});
    return eq(blobsZusammen(a, b).blob.sessions.map(x=>x.id).join(','), 'a,b');
  });
  t('Ohne Grabstein-Karte bleibt die Liste unangetastet', () => {
    const l = [{id:'x'},{id:'y'}];
    return eq(ohneBegrabene(l, null, x=>x.id).length, 2);
  });
  /* Kennungen sind mal Text, mal Zahl (beim Gewicht der Zeitstempel). Als Objektschluessel
     wird beides zu Text -- das muss an beiden Enden gleich passieren, sonst greift der
     Grabstein fuers Gewicht nie. */
  t('Zahl und Text treffen denselben Grabstein', () => {
    return eq(ohneBegrabene([{date:1700}], {'1700': jetzt}, x=>x.date).length, 0);
  });
  t('grabsteineInit legt alle vier Arten an', () => {
    const p = {};
    const g = grabsteineInit(p);
    return (g.sessions && g.meals && g.foods && g.weights && p.geloescht === g)
           || JSON.stringify(g);
  });

  /* ================= Die andere Haelfte: entsteht ueberhaupt ein Grabstein? =================
     🔴 **Fund des Fund-Suchers vom 06.09.2026, experimentell bewiesen.** Die 18 Pruefungen
     oben setzen `geloescht` von Hand (`mitGrab`) und pruefen danach nur `blobsZusammen`.
     Nimmt man alle vier `grabsteinSetzen`-Aufrufe aus den Loeschwegen heraus -- legt das
     Feature aus Nutzersicht also komplett stillt -- bleiben sie **alle gruen**.
     Auch die eingebaute Gegenprobe („Filter stillgelegt -> 10 rot") deckt nur den Abgleich ab.
     ⚠️ Das ist genau die Bauform, nach der gesucht wird: es faellt erst auf, wenn jemand
     beim naechsten Umbau einen Loeschweg anfasst und den Aufruf verliert.
     ➡️ Diese Pruefungen klicken deshalb **echt**, statt den Zustand zu stellen.            */
  // Stellt den echten Zustand hinterher wieder her -- diese Pruefungen fassen `profile`
  // und `sessions` an, nicht nur eine Kopie.
  const mitZustand = (fn) => {
    const alt = { p: JSON.parse(JSON.stringify(profile)), s: sessions.slice(),
                  v: view, d: detailSessionId };
    try { return fn(); }
    finally { profile = alt.p; sessions = alt.s; view = alt.v; detailSessionId = alt.d;
              normalizeProfile(); save(); }
  };
  /* Der Handler haengt an `document`, ein angehaengter Knopf reicht also. `mal` ist fuer
     confirmTwice: erster Klick schaerft, zweiter fuehrt aus. */
  const grabKlick = (attr, wert, mal) => {
    const b = document.createElement('button');
    b.setAttribute(attr, wert); b.textContent = 'x';
    document.body.appendChild(b);
    for(let i=0; i<(mal||1); i++) b.click();
    b.remove();
  };

  t('Loeschen einer Einheit setzt einen Grabstein', () => mitZustand(() => {
    sessions = [einheit('stest', Date.now(), 5)];
    detailSessionId = 'stest';
    grabsteineInit(profile).sessions = {};
    grabKlick('data-act', 'delsess', 2);
    const g = profile.geloescht && profile.geloescht.sessions;
    return !!(g && g.stest) || 'kein Grabstein: ' + JSON.stringify(g);
  }));
  /* 14.09.2026: der Grabstein einer Einheit traegt ihre XP mit. Die Pruefungen zum Abgleich
     stellen den Vermerk von Hand -- ob der Loeschweg ihn wirklich schreibt, zeigt nur ein
     echter Klick (Regel vom 06.09.: das Teil UND den Einbau pruefen). */
  t('Loeschen einer Einheit merkt sich ihre XP', () => mitZustand(() => {
    sessions = [einheit('sxp', Date.now(), 40)];
    detailSessionId = 'sxp';
    grabsteineInit(profile).sessions = {};
    profile.geloeschtXP = {};
    grabKlick('data-act', 'delsess', 2);
    return eq(profile.geloeschtXP && profile.geloeschtXP.sxp, 40);
  }));
  t('Der XP-Vermerk ueberlebt Speichern und Neustart-Aufraeumen', () => mitZustand(() => {
    sessions = [einheit('sxp2', Date.now(), 25)];
    detailSessionId = 'sxp2';
    grabKlick('data-act', 'delsess', 2);
    normalizeProfile();
    const roh = DB.get('profile');
    return (profile.geloeschtXP.sxp2 === 25 && roh && roh.geloeschtXP && roh.geloeschtXP.sxp2 === 25)
           || JSON.stringify({jetzt: profile.geloeschtXP, platte: roh && roh.geloeschtXP});
  }));
  /* Der Grabstein muss den Weg ueber die Platte ueberstehen -- er liegt im Profil und
     wird von `save()` mitgeschrieben. Ohne das waere er nach dem naechsten Start weg. */
  // ➡️ v0.133: frueher ueber eine geloeschte Mahlzeit, seit der Essen-Reiter raus ist ueber eine Einheit.
  t('Der Grabstein ueberlebt das Speichern', () => mitZustand(() => {
    sessions = [einheit('spersist', Date.now(), 5)];
    detailSessionId = 'spersist';
    grabsteineInit(profile).sessions = {};
    grabKlick('data-act', 'delsess', 2);
    const roh = DB.get('profile');
    return !!(roh && roh.geloescht && roh.geloescht.sessions && roh.geloescht.sessions.spersist)
           || 'nicht gespeichert';
  }));

  // ---- Was bewusst NICHT zusammengefuehrt wird ----
  t('Plaene kommen von der Basis, nicht vom anderen Stand', () => {
    const a = blob({programs:[{id:'p1', name:'meiner'}]});
    const b = blob({programs:[{id:'p2', name:'fremder'}]});
    const pr = blobsZusammen(a, b).blob.programs;
    return (pr.length === 1 && pr[0].name === 'meiner') || JSON.stringify(pr);
  });
  t('Einstellungen kommen von der Basis', () => {
    const a = blob({settings:{rest:60}});
    const b = blob({settings:{rest:120}});
    return eq(blobsZusammen(a, b).blob.settings.rest, 60);
  });

  /* Der Zaehler entscheidet, ob nach dem Zusammenfuehren geschoben wird. Zaehlt er zu
     niedrig, bleibt der andere Stand ohne die neuen Eintraege stehen. */
  t('uebernommen zaehlt neue Einheiten', () => {
    const a = blob({}), b = blob({sessions:[einheit('a',100,1), einheit('b',200,1)]});
    return eq(blobsZusammen(a, b).uebernommen, 2);
  });
  t('uebernommen ist 0, wenn nichts dazukommt', () => {
    const a = blob({sessions:[einheit('a',100,1)]});
    const b = blob({sessions:[einheit('a',100,1)]});
    return eq(blobsZusammen(a, b).uebernommen, 0);
  });
  t('uebernommen zaehlt auch neue Gewichtstage', () => {
    const n = Date.now();
    const a = blob({profile:{xp:0, weights:[{date:n, kg:80}]}});
    const b = blob({profile:{xp:0, weights:[{date:n-864e5, kg:79}]}});
    return eq(blobsZusammen(a, b).uebernommen, 1);
  });

  // ---- Robustheit: ein leerer oder halber Gegenstand darf den Abgleich nicht sprengen ----
  t('Nichts als Gegenstand bricht nicht', () => {
    const a = blob({sessions:[einheit('a',100,3)], profile:{xp:3, weights:[]}});
    const r = blobsZusammen(a, null);
    return (r.blob.sessions.length === 1 && r.uebernommen === 0) || JSON.stringify(r);
  });
  t('Leere Basis nimmt alles auf', () => {
    const b = blob({sessions:[einheit('a',100,4)], profile:{xp:4, weights:[]}});
    const r = blobsZusammen({}, b);
    return (r.blob.sessions.length === 1 && r.blob.profile.xp === 4) || JSON.stringify(r.blob);
  });
  t('Gegenstand ohne Profil bricht nicht', () => {
    const a = blob({profile:{xp:2, weights:[{date:Date.now(), kg:80}]}});
    return eq(blobsZusammen(a, {sessions:[]}).blob.profile.weights.length, 1);
  });
  /* Wuerde die Basis mitveraendert, waere der zweite Aufruf in cloudSyncStart verfaelscht --
     dort wird derselbe lokale Stand zweimal als Basis benutzt. */
  t('Die Basis bleibt unveraendert', () => {
    const a = blob({sessions:[einheit('a',100,5)], profile:{xp:5, weights:[]}});
    blobsZusammen(a, blob({sessions:[einheit('b',200,7)]}));
    return (a.sessions.length === 1 && a.profile.xp === 5) || 'Basis wurde angefasst';
  });

  /* ================================ Die Zahlen am Essen im Abgleich (Fund 2, 01.09.2026)
     🔴 blobsZusammen fuehrte NUR die drei Listen zusammen. goal, setup, art, wochen,
     start, startKg und schritte standen in keinem Zweig -- sie fielen unter "basis
     gewinnt", und wenn basis gar kein kcal hatte, wurde oben ein frisches Objekt ohne
     sie gebaut. Fuer Karl sah das aus wie ein zurueckgesetztes Handy: der
     Einrichtungs-Assistent stand wieder da, ohne Meldung, ohne Fehler.
     ⚠️ Dieselbe Handschrift wie der Fall vom 27.08. (Tagesaufgaben, Erfolge,
     Mahlzeiten): repariert wurde, was gemeldet war -- das Tagesziel stand nicht auf der
     Liste. */
  const mitKcal = (o) => blob({profile:Object.assign({xp:0, weights:[]}, o)});

  t('Das Tagesziel kommt vom anderen Geraet herueber', () => {
    const a = mitKcal({kcal:{foods:[], meals:[]}});
    const b = mitKcal({kcal:{foods:[], meals:[], goal:2200}});
    return eq(blobsZusammen(a, b).blob.profile.kcal.goal, 2200);
  });
  /* Der schlimmere der beiden Wege: ein Stand aus der Cloud von VOR dem 23.08. hat gar
     kein kcal. Dann baute der Abgleich {foods:[],meals:[]} -- und alles andere war weg. */
  t('Eine Basis ganz ohne kcal verliert das Ziel nicht', () => {
    const a = blob({profile:{xp:0, weights:[]}});
    const b = mitKcal({kcal:{foods:[], meals:[], goal:1900, setup:true, art:'abnehmen',
                             wochen:12, start:1000, startKg:82, schritte:true}});
    const k = blobsZusammen(a, b).blob.profile.kcal;
    return (k.goal === 1900 && k.setup === true && k.art === 'abnehmen' && k.wochen === 12
            && k.start === 1000 && k.startKg === 82 && k.schritte === true)
           || JSON.stringify(k);
  });
  /* ⚠️ Die Gegenrichtung, und sie ist genauso wichtig: ein Ziel, das hier schon
     steht, darf NICHT ueberschrieben werden. Sonst kaeme das alte Ziel vom zweiten
     Geraet zurueck, sobald es sich meldet -- ein Aendern waere nie von Dauer. */
  t('Ein gesetztes Ziel wird nicht vom anderen Geraet ueberschrieben', () => {
    const a = mitKcal({kcal:{foods:[], meals:[], goal:2000}});
    const b = mitKcal({kcal:{foods:[], meals:[], goal:1500}});
    return eq(blobsZusammen(a, b).blob.profile.kcal.goal, 2000);
  });
  t('Der durchlaufene Assistent kommt nicht zurueck', () => {
    const a = mitKcal({kcal:{foods:[], meals:[]}});
    const b = mitKcal({kcal:{foods:[], meals:[], setup:true}});
    return eq(blobsZusammen(a, b).blob.profile.kcal.setup, true);
  });
  /* Der Schrittmodus ist ausdruecklich AUS -- false ist eine Entscheidung, kein fehlender
     Wert. Eine Pruefung auf Wahrheitswert statt auf "ist da" wuerde ihn verschlucken. */
  t('Ein ausgeschalteter Schrittmodus zaehlt als Wert', () => {
    const a = mitKcal({kcal:{foods:[], meals:[]}});
    const b = mitKcal({kcal:{foods:[], meals:[], schritte:false}});
    return eq(blobsZusammen(a, b).blob.profile.kcal.schritte, false);
  });
  /* 🔴 Die Pruefung, die den Fund ueberdauern soll. Die drei Faelle darueber halten
     die heutigen Felder fest -- diese hier haelt die FORM fest: wer morgen ein neues
     Feld in profile.kcal schreibt und es nicht in KCAL_SKALARE eintraegt, wird rot.
     Ohne sie waere das hier in einem halben Jahr wieder derselbe Fund mit einem anderen
     Feldnamen. Gebaut wie die APP_FASSUNG-Pruefung: Quelltext gegen Quelltext. */
  t('Jedes Feld in profile.kcal wird im Abgleich behandelt', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const listen = ['foods','meals','steps'];   // die drei werden einzeln vereinigt
    const gefunden = new Set();
    const quelle = q.replace(/\/\*[\s\S]*?\*\//g, '');
    let m; const re = /\bk\.([a-zA-Z][a-zA-Z0-9]*)\s*=[^=]/g;
    while((m = re.exec(quelle))) gefunden.add(m[1]);
    const fehlt = Array.from(gefunden).filter(f =>
      listen.indexOf(f) < 0 && KCAL_SKALARE.indexOf(f) < 0);
    return fehlt.length === 0
      || ('nicht im Abgleich: ' + fehlt.join(', ') + ' -- in KCAL_SKALARE eintragen');
  });

  /* ================================ Speichern, das nicht geht (Fund 3, 01.09.2026)
     🔴 DB.set war der einzige Schreiber ohne try/catch -- und der einzige, an dem
     Trainingsdaten haengen. save() schreibt fuenf Schluessel und ruft DANACH
     scheduleSync(): wirft der zweite, steht der erste, die drei danach fehlen, und der
     Abgleich lief nie. Auf dem Bildschirm sah alles richtig aus.
     ⚠️ Diese Pruefungen ersetzen localStorage.setItem durch einen Werfer. Sie
     pruefen NICHT, dass nichts passiert, sondern dass save() durchlaeuft UND Karl es
     sieht -- ein stilles catch wuerde den Absturz verhindern und den Verlust behalten. */
  const mitKaputtemSpeicher = (fn) => {
    const echt = Storage.prototype.setItem;
    const merk = speicherKaputt;
    const leiste = document.getElementById('speicherwarnung');
    Storage.prototype.setItem = function(){ throw new DOMException('voll', 'QuotaExceededError'); };
    try { return fn(); }
    finally { Storage.prototype.setItem = echt;
              speicherKaputt = merk;
              if(leiste) leiste.classList.remove('show'); }
  };

  t('Ein voller Speicher wirft save() nicht aus der Bahn', () => mitKaputtemSpeicher(() => {
    try { save(); } catch(e) { return 'save() hat geworfen: ' + e; }
    return true;
  }));
  t('Ein voller Speicher zeigt die rote Leiste', () => mitKaputtemSpeicher(() => {
    save();
    const l = document.getElementById('speicherwarnung');
    return (l && l.classList.contains('show')) || 'die Leiste bleibt unsichtbar';
  }));
  /* ⚠️ Der Abgleich muss WEITERLAUFEN, wenn das Geraet nichts behaelt -- dann ist
     die Cloud der einzige Ort, an dem der Satz noch ankommen kann. Frueher wurde
     scheduleSync() uebersprungen, weil die Ausnahme vorher aus dem Klick-Handler flog. */
  t('Trotz vollem Speicher wird noch abgeglichen', () => mitKaputtemSpeicher(() => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf('function save(){');
    if(i < 0) return 'save() nicht gefunden';
    const r = q.slice(i, i + 700).replace(/\/\*[\s\S]*?\*\//g, '');
    return r.indexOf('scheduleSync()') > r.indexOf('speicherWarnen')
      || 'scheduleSync() steht nicht mehr hinter der Warnung';
  }));
  t('Geht der Speicher wieder, meldet DB.set das auch', () => {
    return DB.set('pruefwert', {a:1}) === true || 'DB.set meldet false, obwohl es ging';
  });
  t('Ein voller Speicher meldet sich als false, nicht als Ausnahme',
    () => mitKaputtemSpeicher(() => eq(DB.set('pruefwert', {a:1}), false)));

  // ================================================================ Passwort vergessen
  /* Eingebaut am 24.08.2026, uebernommen von angel-log (v57-v59). Bis dahin gab es keinen
     Weg zurueck: wer sein Passwort vergass, war endgueltig ausgesperrt. Karl ist genau das
     am 18.08. bei angel-log selbst passiert, und seit dem 23.08. testet Bruno diese App. */

  // ---- Die Stunde Pause. Sie ist keine Sicherheitssperre, sondern schuetzt das gemeinsame
  // Kontingent von 2 Mails je Stunde davor, dass ein Ungeduldiger es allein aufbraucht.
  const ohneBremse = (fn) => {
    const alt = localStorage.getItem(BREMSE_KEY);
    try { localStorage.removeItem(BREMSE_KEY); return fn(); }
    finally { if (alt === null) localStorage.removeItem(BREMSE_KEY);
              else localStorage.setItem(BREMSE_KEY, alt); }
  };

  t('Frisch ist nichts gebremst', () => ohneBremse(() => eq(bremseRestMin('a@x.de'), 0)));
  t('Nach dem Absenden ist eine Stunde Pause', () => ohneBremse(() => {
    bremseSetzen('a@x.de');
    const r = bremseRestMin('a@x.de');
    return (r > 55 && r <= 60) || r + ' Minuten Rest';
  }));
  /* Der Schluessel ist die ADRESSE, nicht das Geraet. Wer beim ersten Versuch das falsche
     Konto erwischt hat, muss sofort das richtige probieren duerfen -- geraeteweit haette
     die Bremse genau die richtige Handlung bestraft. */
  t('Gebremst wird je Adresse, nicht je Geraet', () => ohneBremse(() => {
    bremseSetzen('a@x.de');
    return eq(bremseRestMin('b@x.de'), 0);
  }));
  t('Grossschreibung ist dieselbe Adresse', () => ohneBremse(() => {
    bremseSetzen('a@x.de');
    return (bremseRestMin('  A@X.DE  ') > 0) || 'nicht erkannt';
  }));
  // Das Geraet soll nie laenger als eine Stunde festhalten, wer hier zurueckgesetzt hat.
  t('Abgelaufenes wird beim Schreiben weggeraeumt', () => ohneBremse(() => {
    localStorage.setItem(BREMSE_KEY, JSON.stringify({'alt@x.de': Date.now() - 2*60*60*1000}));
    bremseSetzen('neu@x.de');
    const o = bremseLesen();
    return (!('alt@x.de' in o) && ('neu@x.de' in o)) || JSON.stringify(o);
  }));

  // ---- Der Rueckweg aus der Mail
  const mitHash = (h, fn) => {
    const vorher = location.hash, tk = resetToken, rf = resetRefresh;
    try { location.hash = h; return fn(); }
    finally { resetToken = tk; resetRefresh = rf;
              try { location.hash = vorher; } catch (e) {} }
  };

  t('Ohne Rautenteil passiert nichts', () => mitHash('', () => eq(rueckkehrAusMail(), null)));
  /* ⚠️ Wichtig: der geteilte Trainingsplan kommt als "#p=..." herein. Wuerde der
     Ruecksetz-Weg den auch anfassen, waere das Plan-Teilen kaputt. */
  t('Ein geteilter Plan im Link wird nicht angefasst', () =>
    mitHash('#p=abc', () => eq(rueckkehrAusMail(), null)));
  t('Recovery-Link setzt den Token', () =>
    mitHash('#access_token=TOK123&refresh_token=REF456&type=recovery', () => {
      const r = rueckkehrAusMail();
      return (r && r.token === 'TOK123' && resetToken === 'TOK123' && resetRefresh === 'REF456')
        || JSON.stringify(r);
    }));
  /* ⚠️ Ein Zugangs-Token im Verlauf des Browsers ist genau das, was man nicht will --
     und beim Teilen der Adresse ginge er mit. */
  t('Der Token wird aus der Adresszeile geraeumt', () =>
    mitHash('#access_token=TOK123&type=recovery', () => {
      rueckkehrAusMail();
      return (location.hash.indexOf('TOK123') === -1) || 'Token steht noch in der Adresse';
    }));
  // Ohne diesen Zweig staende der Anmelde-Schirm nach einem alten Link wortlos da.
  t('Abgelaufener Link sagt, dass er abgelaufen ist', () =>
    mitHash('#error=access_denied&error_description=Email+link+is+invalid+or+has+expired', () => {
      const r = rueckkehrAusMail();
      return (r && /abgelaufen/i.test(r.fehler)) || JSON.stringify(r);
    }));
  t('Ein Link ohne Token gibt keinen Token her', () =>
    mitHash('#type=recovery', () => {
      const r = rueckkehrAusMail();
      return (r && r.fehler && !r.token) || JSON.stringify(r);
    }));

  // ---- Der Weg muss auch sichtbar sein, sonst findet ihn niemand
  const mitGate = (modus, fn) => {
    const v = view, am = authMode, inhalt = app.innerHTML;
    try { authMode = modus; renderAuthGate(); return fn(app.innerHTML); }
    finally { view = v; authMode = am; app.innerHTML = inhalt; }
  };
  t('Auf dem Anmelde-Schirm steht "Passwort vergessen?"', () =>
    mitGate('login', h => h.indexOf('Passwort vergessen?') >= 0 || 'steht nicht da'));
  t('Beim Registrieren steht es nicht', () =>
    mitGate('register', h => h.indexOf('Passwort vergessen?') < 0 || 'steht faelschlich da'));
  t('Der Vergessen-Schirm hat ein E-Mail-Feld', () =>
    mitGate('vergessen', h => h.indexOf('id="rs_mail"') >= 0 || 'kein Feld'));
  // Zweimal eingeben, damit kein Vertipper drin bleibt (angel-log v58).
  t('Das neue Passwort wird zweimal eingegeben', () =>
    mitGate('neuespw', h => (h.indexOf('id="np_pw"') >= 0 && h.indexOf('id="np_pw2"') >= 0)
      || 'nur ein Feld'));

  // ================================================================ Anmelden nur mit E-Mail
  /* Eingebaut am 24.08.2026, uebernommen von angel-log v56. Bis dahin ging Anmelden auch
     mit dem Benutzernamen -- die App holte dafuer ueber `email_for_username` erst die
     Adresse, und diese Funktion war zwangslaeufig fuer NICHT Angemeldete offen. Wer einen
     Namen erriet, bekam die E-Mail dazu. Live gemessen: HTTP 200 ohne Anmeldung. */

  // Die Funktion darf aus der App heraus nicht mehr gerufen werden.
  t('Die App ruft email_for_username nicht mehr', () =>
    (typeof authSignIn === 'function'
      && !/supaRPC\(\s*['\"]email_for_username/.test(authSignIn.toString()))
    || 'der Aufruf steht noch drin');


  /* ⚠️ Der Prueframen ist synchron -- authSignIn ist es nicht. Geprueft wird deshalb der
     Quelltext der Funktion, nicht ihr Ablauf: dass ueberhaupt auf das @ geprueft wird und
     dass es dafuer einen EIGENEN Satz gibt. Ohne den haelt derjenige sein Passwort fuer
     falsch und probiert es immer wieder. */
  /* ⚠️ Diese Pruefung hiess zuerst nur "wird auf @ geprueft" -- und war damit auch gegen
     die ALTE Fassung gruen: die prueft ebenfalls auf @, nur um danach nachzuschlagen
     statt abzubrechen. Gruen aus dem falschen Grund. Geprueft wird deshalb, dass auf die
     Pruefung ein `throw` folgt und kein Nachschlagen. */
  t('Ohne @ wird abgebrochen statt nachgeschlagen', () => {
    const q = authSignIn.toString().replace(/\s+/g, ' ');
    return /includes\( ?['\"]@['\"] ?\) ?\) ?throw/.test(q) || 'auf die @-Pruefung folgt kein throw';
  });
  t('Der Benutzername bekommt einen eigenen Satz', () => {
    const q = authSignIn.toString();
    return /E-Mail-Adresse, nicht deinen Benutzernamen/.test(q) || 'kein eigener Satz';
  });
  // Ob es einen Namen GIBT, bleibt abfragbar -- die Registrierung braucht das.
  t('username_taken wird weiter benutzt', () =>
    (/nameVergeben\(/.test(authSignUp.toString()) && /username_taken/.test(nameVergeben.toString()))
      || 'wird nicht mehr gefragt');
  /* ---- Die Bremse (15.09.2026): ein 429 darf die Namens-Pruefung nicht ausschalten ----
     🔴 Ueber supaRPC waere ein 429 RPC_FEHLER -- und die Registrierung liefe mit einem
     Hinweis TROTZDEM weiter. Geprueft am Einbau: authSignUp mit einem 429 muss abbrechen,
     BEVOR es zum Anlegen (`/auth/v1/signup`) kommt. */
  await tA('Bei 429 bricht die Registrierung ab, bevor ein Konto angelegt wird', async () => {
    const mF = window.fetch; let signup = 0;
    window.fetch = async (url) => {
      if (String(url).indexOf('/auth/v1/signup') > -1) { signup++; return { ok:false, status:400, json: async () => ({}) }; }
      return { ok:false, status:429, json: async () => ({ message:'zu viele Anfragen' }) };
    };
    let fehler = '';
    try { await authSignUp('karl', 'k@example.org', 'geheim123'); }
    catch (e) { fehler = String(e); }
    finally { window.fetch = mF; }
    if (signup) return 'trotz 429 wurde ein Konto angelegt';
    return /zu viele Versuche/i.test(fehler) || 'Meldung: ' + fehler;
  });
  /* ---- Keine gleichen Namen (15.09.2026, Karl: „es darf keine gleichen geben") ----
     Die Sperre sitzt in der Datenbank. Geprueft wird hier (1) dass die .sql sie wirklich an
     auth.users haengt, fuer Anlegen UND Aendern, ohne Gross/Klein -- und (2) dass die App aus der
     nichtssagenden Supabase-Meldung wieder „Username ist schon vergeben" macht. */
  t('Die Namens-Sperre haengt als Trigger an auth.users, fuer Anlegen und Aendern', () => {
    const sql = (window.SQL_QUELLEN || {})['supabase-namen-eindeutig.sql'];
    if (!sql) return 'supabase-namen-eindeutig.sql fehlt';
    const ohne = sql.replace(/--[^\n]*/g, '');
    if (!/create\s+trigger\s+gym_name_eindeutig\s+before\s+insert\s+or\s+update\s+of\s+raw_user_meta_data\s+on\s+auth\.users/i.test(ohne))
      return 'Trigger nicht vor insert/update an auth.users';
    if (!/lower\s*\(\s*trim/i.test(ohne)) return 'Vergleich nicht ohne Gross/Klein und Rand';
    if (!/pg_advisory_xact_lock/i.test(ohne)) return 'keine Sperre gegen gleichzeitige Registrierung';
    return /u\.id\s*<>\s*new\.id/i.test(ohne) || 'das eigene Konto wird nicht ausgenommen';
  });
  await tA('Scheitert die Registrierung an der Namens-Sperre, heisst es „Username ist schon vergeben"', async () => {
    const mF = window.fetch; let fragen = 0;
    window.fetch = async (url) => {
      if (String(url).indexOf('/auth/v1/signup') > -1)
        return { ok:false, status:500, json: async () => ({ msg:'Database error saving new user' }) };
      fragen++;   // username_taken: erst frei (vor dem Anlegen), dann vergeben (nach dem Fehlschlag)
      return { ok:true, status:200, json: async () => fragen > 1 };
    };
    let fehler = '';
    try { await authSignUp('karl', 'k@example.org', 'geheim123'); }
    catch (e) { fehler = String(e); }
    finally { window.fetch = mF; }
    if (fragen !== 2) return 'es wurde ' + fragen + 'x nach dem Namen gefragt statt 2x';
    return fehler === 'Username ist schon vergeben.' || 'Meldung: ' + fehler;
  });
  await tA('Die echte Antwort der Namens-Sperre (gemessen 15.09.) wird zu „Username ist schon vergeben"', async () => {
    const mF = window.fetch; let fragen = 0;
    window.fetch = async (url) => {
      if (String(url).indexOf('/auth/v1/signup') > -1)
        return { ok:false, status:500, json: async () => ({ code:'23505', message:'Benutzername vergeben' }) };
      fragen++; return { ok:true, status:200, json: async () => false };
    };
    let fehler = '';
    try { await authSignUp('karl', 'k@example.org', 'geheim123'); }
    catch (e) { fehler = String(e); }
    finally { window.fetch = mF; }
    return fehler === 'Username ist schon vergeben.' || 'Meldung: ' + fehler;
  });
  await tA('Andere Registrierungsfehler bleiben, wie sie sind', async () => {
    const mF = window.fetch; let fragen = 0;
    window.fetch = async (url) => {
      if (String(url).indexOf('/auth/v1/signup') > -1)
        return { ok:false, status:422, json: async () => ({ msg:'User already registered' }) };
      fragen++; return { ok:true, status:200, json: async () => false };
    };
    let fehler = '';
    try { await authSignUp('karl', 'k@example.org', 'geheim123'); }
    catch (e) { fehler = String(e); }
    finally { window.fetch = mF; }
    return (fehler === 'User already registered' && fragen === 1) || 'Meldung: ' + fehler + ' / gefragt: ' + fragen;
  });
  await tA('nameVergeben unterscheidet 429 von einem echten Fehler', async () => {
    const mF = window.fetch; const r = {};
    try {
      window.fetch = async () => ({ ok:false, status:429, json: async () => ({}) });
      r.bremse = await nameVergeben('x');
      window.fetch = async () => ({ ok:false, status:500, json: async () => ({}) });
      r.fehler = await nameVergeben('x');
      window.fetch = async () => ({ ok:true, status:200, json: async () => false });
      r.frei = await nameVergeben('x');
    } finally { window.fetch = mF; }
    if (r.bremse !== NAME_ZU_VIELE) return '429 wird nicht als Bremse erkannt';
    if (r.fehler !== RPC_FEHLER) return '500 ist kein RPC_FEHLER';
    return r.frei === false || 'eine echte Antwort kommt nicht durch: ' + String(r.frei);
  });

  // ---- Die Bequemlichkeit, die dafuer zurueckkommt
  const ohneMail = (fn) => {
    const alt = localStorage.getItem(LETZTE_MAIL_KEY);
    try { localStorage.removeItem(LETZTE_MAIL_KEY); return fn(); }
    finally { if (alt === null) localStorage.removeItem(LETZTE_MAIL_KEY);
              else localStorage.setItem(LETZTE_MAIL_KEY, alt); }
  };
  const gate = (modus) => {
    const v = view, am = authMode, inhalt = app.innerHTML;
    try { authMode = modus; renderAuthGate(); return app.innerHTML; }
    finally { view = v; authMode = am; app.innerHTML = inhalt; }
  };

  t('Ohne Vorgeschichte ist das Feld leer', () => ohneMail(() =>
    gate('login').indexOf('value=""') >= 0 || 'kein leeres Feld'));
  t('Die zuletzt benutzte Adresse steht im Feld', () => ohneMail(() => {
    letzteMailMerken('karl@example.de');
    return gate('login').indexOf('karl@example.de') >= 0 || 'steht nicht im Feld';
  }));
  /* Beim Registrieren waere es die Adresse eines ANDEREN Kontos -- und das faellt beim
     Tippen niemandem auf. */
  t('Beim Registrieren bleibt das Feld leer', () => ohneMail(() => {
    letzteMailMerken('karl@example.de');
    return gate('register').indexOf('karl@example.de') < 0 || 'steht faelschlich da';
  }));
  t('Das Feld ist ein echtes E-Mail-Feld', () => ohneMail(() => {
    const h = gate('login');
    return (h.indexOf('type="email"') >= 0 && h.indexOf('inputmode="email"') >= 0)
      || 'kein E-Mail-Feld';
  }));
  // Sie soll das Abmelden ueberleben -- genau danach soll sie ja noch dastehen.
  t('Die Adresse liegt nicht im Konto', () => ohneMail(() => {
    letzteMailMerken('karl@example.de');
    const sess = DB.get('session', null);
    return (JSON.stringify(sess || {}).indexOf('karl@example.de') < 0) || 'steht im Konto';
  }));
  t('Sie verlaesst das Geraet nicht', () => ohneMail(() => {
    letzteMailMerken('karl@example.de');
    return (JSON.stringify(appDataBlob()).indexOf('karl@example.de') < 0)
      || 'wandert in die Cloud';
  }));

  // 🗑️ v0.129: Die Pruefungen zur Datenschutzerklaerung sind mit ihr raus.

  // ================================================================ Selber Tag
  t('Morgens und abends ist derselbe Tag', () =>
    sameDay(new Date(2026,7,22,7,30).getTime(), new Date(2026,7,22,23,50).getTime()) || 'nein');
  t('Ueber Mitternacht ist ein anderer Tag', () =>
    !sameDay(new Date(2026,7,22,23,59).getTime(), new Date(2026,7,23,0,1).getTime()) || 'doch');

  // ================================================================ Text absichern
  t('Spitze Klammern werden entschaerft', () => eq(esc('<script>'), '&lt;script&gt;'));
  t('Anfuehrungszeichen werden entschaerft', () => eq(esc('a"b'), 'a&quot;b'));
  t('Kaufmanns-Und wird entschaerft', () => eq(esc('a&b'), 'a&amp;b'));
  t('Reihenfolge stimmt (kein doppeltes Ersetzen)', () => eq(esc('<a&b>'), '&lt;a&amp;b&gt;'));
  t('esc vertraegt null', () => eq(esc(null), 'null'));

  // ================================================================ Plan teilen
  t('Kodieren und zurueck', () => eq(b64dec(b64enc('Hallo Welt')), 'Hallo Welt'));
  t('Umlaute ueberstehen den Weg', () => eq(b64dec(b64enc('Kniebeuge Schrägbank ÄÖÜß')), 'Kniebeuge Schrägbank ÄÖÜß'));
  t('Code enthaelt nichts URL-Gefaehrliches', () => {
    const c = b64enc('a/b+c?d=e ÄÖÜ');
    return !/[+/=]/.test(c) || 'enthaelt ' + c;
  });
  t('Plan-Code laesst sich wieder lesen', () => {
    const prog = {id:'x', name:'Testplan', plans:[
      {id:'p1', name:'Push', day:0, exercises:[{id:'e1', name:'Bankdrücken', sets:3}]}]};
    const d = JSON.parse(b64dec(planCode(prog)));
    return (d.v === 2 && d.name === 'Testplan' && d.p.length === 1
            && d.p[0].e[0][0] === 'Bankdrücken') || JSON.stringify(d);
  });
  t('Trainings ohne Uebungen fliegen raus', () => {
    const prog = {id:'x', name:'Leer', plans:[{id:'p1', name:'Nix', day:0, exercises:[]}]};
    return eq(JSON.parse(b64dec(planCode(prog))).p.length, 0);
  });
  t('Lange Namen werden gekuerzt', () => {
    const lang = 'A'.repeat(200);
    const prog = {id:'x', name:lang, plans:[
      {id:'p1', name:lang, day:0, exercises:[{id:'e1', name:lang, sets:3}]}]};
    const d = JSON.parse(b64dec(planCode(prog)));
    return (d.name.length === 40 && d.p[0].n.length === 40 && d.p[0].e[0][0].length === 60)
      || [d.name.length, d.p[0].n.length, d.p[0].e[0][0].length].join('/');
  });


  // ================================================================ Pausen-Uhr
  // Regression zum 05.08.2026: "ein stehenbleibender Pausen-Timer".
  t('Start setzt Rest und Gesamt', () => {
    startRest(90); const r = (rest.remaining === 90 && rest.total === 90);
    stopRest(); return r || (rest.remaining + '/' + rest.total);
  });
  t('Beenden raeumt die Uhr ganz weg', () => {
    startRest(90); endRest();
    return (rest.remaining === 0 && rest.total === 0 && rest.id === null)
      || (rest.remaining + '/' + rest.total + '/' + rest.id);
  });
  t('Anhalten laesst die Restzeit stehen', () => {
    startRest(90); stopRest();
    const r = (rest.remaining === 90 && rest.id === null);
    endRest(); return r || 'Rest ' + rest.remaining;
  });
  t('Minus geht nicht unter null', () => {
    startRest(10); adjust(-60);
    const r = (rest.remaining === 0);
    endRest(); return r || ('ist ' + rest.remaining);
  });
  t('Plus verlaengert auch die Gesamtzeit', () => {
    startRest(30); adjust(30);
    const r = (rest.remaining === 60 && rest.total === 60);
    endRest(); return r || (rest.remaining + '/' + rest.total);
  });
  t('Aus dem Stand startet Plus eine neue Pause', () => {
    endRest(); adjust(30);
    const r = (rest.remaining === 30 && rest.id !== null);
    endRest(); return r || (rest.remaining + '/' + rest.id);
  });
  t('Bei null haelt die Uhr von selbst an', () => {
    startRest(1); tick(Date.now()+1100);
    const r = (rest.remaining <= 0 && rest.id === null);
    endRest(); return r || (rest.remaining + '/' + rest.id);
  });
  t('Nach dem Beenden ist die Leiste weg', () => {
    startRest(30); endRest();
    return !tb.classList.contains('show') || 'Leiste steht noch';
  });

  // ================================================================ NEU: Ernaehrung rechnet mit dem Gewicht
  const KCAL_VORHER = JSON.stringify(profile.kcal || {});
  const GEW_VORHER  = JSON.stringify(profile.weights || []);

  // ⚠️ Das Eiweissziel haengt seit dem 22.08.2026 auch am Trainingstag. Damit die
  // Pruefungen nicht vom Wochentag abhaengen, wird der Plan hier bewusst geleert.
  const PLAENE_VORHER = plans;
  const SESS_VORHER2 = sessions;

  plans = PLAENE_VORHER; sessions = SESS_VORHER2;





  // ================================================================ NEU: Regelkreis Waage <-> Essen
  const T = 864e5;







  // ================================================================ NEU: Trainings-Teil auf Herz und Nieren
  const PROG_VORHER = JSON.stringify(programs);
  const PLANS_VORHER = JSON.stringify(plans);
  const XP_VORHER = profile.xp;

  // ---- Startbestand fuer ein neues Konto ----
  /* v0.158: kein Beispielplan mehr (Karl: „Ja, auch weg"). Der erste eigene Plan muss dafuer sofort der aktuelle sein:
     `plans` zeigte sonst auf den losen Platzhalter, und das Training stand nie auf der Startseite. */
  t('Aus dem leeren Bestand: der erste Plan ist sofort der aktuelle', () => {
    const pV = programs, prV = profile.prog, vV = view, dV = obDraft, oV = profile.onboarded, tV = profile.tour;
    try {
      programs = []; profile.prog = null; profile.tour = true; bindPlans();
      startOnboard(); obDraft.name = 'Erster'; obDraft.n = 1; obDraft.days = [todayIdx()]; obStep = OB_LAST; renderOnboard();
      app.querySelector('[data-act="ob:finish"]').click();
      if (programs.length !== 1) return 'kein Plan angelegt: ' + programs.length;
      const h = planForToday();
      return (!!h && h === programs[0].plans[0]) || 'das Training von heute wird nicht gefunden';
    } finally {
      programs = pV; profile.prog = prV; profile.onboarded = oV; profile.tour = tV; obDraft = dV;
      bindPlans(); save(); view = vV; render();
    }
  });

  // ---- Der Assistent baut die Plaene ----
  t('Assistent: so viele Trainings wie gewaehlte Tage', () => {
    profile.days = [0,2,4]; profile.vol = 'high'; profile.favs = [];
    return eq(buildPlans().length, 3);
  });
  t('Assistent: die gewaehlten Tage stehen drin', () => {
    profile.days = [0,2,4];
    return eq(buildPlans().map(p => p.day).join(','), '0,2,4');
  });
  t('Assistent: Tage werden sortiert', () => {
    profile.days = [4,0,2];
    return eq(buildPlans().map(p => p.day).join(','), '0,2,4');
  });
  t('Assistent: viel Volumen gibt 6 Uebungen', () => {
    profile.days = [0,2,4]; profile.vol = 'high';
    return eq(buildPlans()[0].exercises.length, 6);
  });
  t('Assistent: wenig Volumen gibt 5 Uebungen', () => {
    profile.vol = 'low';
    return eq(buildPlans()[0].exercises.length, 5);
  });
  t('Assistent: keine Uebung doppelt im selben Training', () => {
    profile.vol = 'high'; profile.days = [0,1,2,3,4,5];
    for (const p of buildPlans()){
      const n = p.exercises.map(e => e.name);
      if (new Set(n).size !== n.length) return p.name + ' hat Dubletten';
    }
    return true;
  });
  t('Assistent: jede erzeugte Uebung hat einen Namen', () => {
    profile.days = [0,2,4];
    const ohne = [].concat(...buildPlans().map(p => p.exercises)).filter(e => !e.name);
    return ohne.length ? ohne.length + ' ohne Namen' : true;
  });
  t('Ohne gewaehlte Tage baut der Assistent nichts', () => { profile.days = []; return eq(buildPlans().length, 0); });

  // ---- Lieblingsuebungen kommen zuerst ----
  t('Lieblingsuebung steht vorn', () => {
    profile.vol = 'high'; profile.favs = ['Dips (Brust)'];
    return eq(pickExercises('push')[0], 'Dips (Brust)');
  });
  t('Lieblingsuebung aus einer fremden Gruppe wird ignoriert', () => {
    profile.favs = ['Kniebeuge'];                       // Beine, aber Tag ist push
    return (pickExercises('push')[0] !== 'Kniebeuge') || 'Beinuebung am Push-Tag';
  });
  t('Auswahl bleibt bei der Obergrenze', () => {
    profile.favs = ['Dips (Brust)','Seitheben','Bankdrücken']; profile.vol = 'high';
    return eq(pickExercises('push').length, 6);
  });
  t('Auswahl enthaelt nichts doppelt', () => {
    profile.favs = ['Bankdrücken'];                     // steht auch im Vorrat
    const l = pickExercises('push');
    return new Set(l).size === l.length || l.join(',');
  });
  t('Jeder Split-Tag liefert ueberhaupt Uebungen', () => {
    profile.favs = [];
    for (const key of Object.keys(DAYPOOL))
      if (!pickExercises(key).length) return key + ' liefert nichts';
    return true;
  });

  // ---- XP einer Einheit ----
  // ➡️ 14.09.2026, Karls Werte: Einheit 40 (war 50), Rekord 20 (war 25).
  t('XP: Grundbetrag von 40 auch ohne Volumen', () => eq(sessXP([{sets:[{done:true, weight:0, reps:10}]}]), 50));
  t('XP: je abgehaktem Satz 10', () => eq(sessXP([{sets:[{done:true},{done:true},{done:true}]}]), 70));
  t('XP: je 1000 kg Volumen 20 dazu', () =>
    eq(sessXP([{sets:[{done:true, weight:100, reps:10}]}]), 10 + 40 + 20));
  t('XP: Aufwaermsaetze bringen nichts', () => {
    const ohne = sessXP([{sets:[{done:true, weight:60, reps:10}]}]);
    const mit  = sessXP([{sets:[{warm:true, done:true, weight:60, reps:10},{done:true, weight:60, reps:10}]}]);
    return eq(ohne, mit);
  });
  t('XP: nicht abgehakte Saetze bringen nichts', () =>
    eq(sessXP([{sets:[{done:false, weight:100, reps:10}]}]), 40));

  // ---- XP nachfuehren, wenn eine alte Einheit geaendert wird ----
  t('Nachrechnen hebt die XP, wenn mehr drin steht', () => {
    profile.xp = 1000;
    const s = {id:'x', date:Date.now(), xp:50, entries:[{name:'A', sets:[{done:true, weight:0, reps:10},{done:true}]}]};
    sessRecalc(s);
    return (s.xp === 60 && profile.xp === 1010) || (s.xp + '/' + profile.xp);
  });
  t('Nachrechnen senkt die XP, wenn weniger drin steht', () => {
    profile.xp = 1000;
    const s = {id:'x', date:Date.now(), xp:200, entries:[{name:'A', sets:[{done:true}]}]};
    sessRecalc(s);
    return (s.xp === 50 && profile.xp === 850) || (s.xp + '/' + profile.xp);
  });
  t('XP fallen beim Nachrechnen nie unter 0', () => {
    profile.xp = 10;
    const s = {id:'x', date:Date.now(), xp:5000, entries:[{name:'A', sets:[{done:true}]}]};
    sessRecalc(s);
    return (profile.xp >= 0) || ('ist ' + profile.xp);
  });
  // ⚠️ Bekannte Luecke, hier festgehalten statt uebersehen: Einheiten von VOR dem
  // 06.08.2026 haben kein xp-Feld. Wird so eine im Verlauf geaendert, bleibt der
  // Punktestand stehen — er kann dann nicht mehr stimmen.
  t('Alte Einheit ohne xp-Feld laesst den Punktestand unangetastet', () => {
    profile.xp = 1000;
    const s = {id:'alt', date:Date.now(), entries:[{name:'A', sets:[{done:true}]}]};
    sessRecalc(s);
    return eq(profile.xp, 1000);
  });

  // ---- Trainingstage und Wochentage ----
  // ⚠️ Hier lag ICH zuerst falsch, nicht der Code: ich hatte erwartet, dass
  // nextTrainingDay() niemals auf heute zeigt. Trainiert jemand nur montags, ist der
  // naechste Trainingstag aber sehr wohl wieder ein Montag. Und die Funktion wird
  // ohnehin NUR aufgerufen, wenn heute nichts ansteht (renderHome, else-Zweig) —
  // der vermeintliche Fehlerfall kann gar nicht auftreten.
  t('Nur ein Wochentag im Plan: naechster Termin ist in einer Woche', () => {
    plans = [{id:'a', name:'Nur heute', day:todayIdx(), exercises:[]}];
    const n = nextTrainingDay();
    return (n && n.d === todayIdx() && n.p.name === 'Nur heute') || JSON.stringify(n);
  });
  t('Naechster Trainingstag wird gefunden', () => {
    plans = [{id:'a', name:'Morgen', day:(todayIdx()+1)%7, exercises:[]}];
    const n = nextTrainingDay();
    return (n && n.d === (todayIdx()+1)%7) || JSON.stringify(n);
  });
  t('Ohne Plaene kein naechster Trainingstag', () => { plans = []; return eq(nextTrainingDay(), null); });
  t('Verpasst: gestern war Trainingstag und nichts passiert', () => {
    plans = [{id:'a', name:'Gestern', day:(todayIdx()+6)%7, exercises:[]}];
    sessions = [];
    const pr = activeProg(), alt = pr.created;
    try {
      pr.created = Date.now()-10*864e5;
      if (missedYesterday() !== true) return 'nicht erkannt';
      pr.created = Date.now();                       // heute erst angelegt
      return missedYesterday() === false || 'ein heute angelegter Plan gilt als gestern verpasst';
    } finally { pr.created = alt; }
  });
  t('Nicht verpasst, wenn gestern trainiert wurde', () => {
    plans = [{id:'a', name:'Gestern', day:(todayIdx()+6)%7, exercises:[]}];
    sessions = [{date: Date.now()-864e5, entries:[]}];
    return missedYesterday() === false || 'faelschlich verpasst';
  });
  t('Ohne Plan fuer gestern nichts verpasst', () => {
    plans = []; sessions = [];
    return missedYesterday() === false || 'verpasst ohne Plan';
  });

  // ---- Plan teilen und wieder einlesen ----
  t('Geteilter Plan kommt vollstaendig zurueck', () => {
    const prog = {id:'p', name:'Sommerplan', plans:[
      {id:'t1', name:'Push', day:0, warmup:true,  exercises:[{id:'e1', name:'Bankdrücken', sets:4, vol:'low'}]},
      {id:'t2', name:'Pull', day:2, warmup:false, exercises:[{id:'e2', name:'Klimmzüge',   sets:3, vol:'high'}]}
    ]};
    const d = JSON.parse(b64dec(planCode(prog)));
    return (d.name === 'Sommerplan' && d.p.length === 2 && d.p[0].d === 0 && d.p[1].d === 2
            && d.p[0].w === 1 && d.p[1].w === 0
            && d.p[0].e[0][0] === 'Bankdrücken' && d.p[0].e[0][1] === 4 && d.p[0].e[0][2] === 'l')
           || JSON.stringify(d);
  });
  // ⚠️ Montag ist Tag 0. Eine Pruefung auf "wahr/falsch" statt auf "ist null" wuerde
  // den Montag verschlucken — der klassische Nullwert-Fehler.
  t('Montag (Tag 0) ueberlebt das Teilen', () => {
    const prog = {id:'p', name:'X', plans:[
      {id:'t', name:'Mo', day:0, exercises:[{id:'e', name:'A', sets:3}]}]};
    return eq(JSON.parse(b64dec(planCode(prog))).p[0].d, 0);
  });
  t('Training ohne Tag bleibt ohne Tag', () => {
    const prog = {id:'p', name:'X', plans:[
      {id:'t', name:'Frei', day:null, exercises:[{id:'e', name:'A', sets:3}]}]};
    return eq(JSON.parse(b64dec(planCode(prog))).p[0].d, null);
  });

  // ---- Abgleich-Datensatz hin und zurueck ----
  t('Abgleich: Plaene und Einheiten kommen zurueck', () => {
    programs = [{id:'p1', name:'Plan A', plans:[{id:'t', name:'Push', day:1, exercises:[]}]}];
    bindPlans(); sessions = [{id:'s', date:Date.now(), entries:[]}]; profile.xp = 777;
    const blob = JSON.parse(JSON.stringify(appDataBlob()));
    programs = []; sessions = []; profile = {xp:0};
    loadBlob(blob);
    return (programs.length === 1 && programs[0].name === 'Plan A'
            && sessions.length === 1 && profile.xp === 777) || 'Rundlauf verloren';
  });
  // ⚠️ Alte Sicherungen (vor dem 05.08.2026) kennen nur `plans`, keine `programs`.
  t('Abgleich: alter Bestand ohne programs geht nicht verloren', () => {
    programs = [];
    loadBlob({plans:[{id:'t', name:'Altes Training', day:3, exercises:[]}], sessions:[], profile:{xp:5}});
    return (programs.length === 1 && programs[0].plans[0].name === 'Altes Training')
           || JSON.stringify(programs);
  });
  t('Abgleich vertraegt einen leeren Datensatz', () => {
    const vorher = programs.length;
    loadBlob(null); loadBlob({});
    return eq(programs.length, vorher);
  });

  programs = JSON.parse(PROG_VORHER); plans = JSON.parse(PLANS_VORHER);
  profile.xp = XP_VORHER; bindPlans();

  // ---- Kurven ----
  t('Kurve braucht mindestens zwei Punkte', () => eq(lineChart([80], 300, 110), ''));
  t('Kurve mit zwei Punkten baut', () => lineChart([80,79], 300, 110).includes('<svg') || 'kein SVG');
  // ⚠️ Der Klassiker: alle Werte gleich -> (max-min)=0 -> Division durch null -> NaN im SVG.
  t('Lauter gleiche Werte ergeben keine NaN', () => {
    const svg = lineChart([80,80,80], 300, 110);
    return !/NaN/.test(svg) || 'NaN in der Kurve';
  });
  t('Negative Werte ergeben keine NaN', () => !/NaN/.test(lineChart([-5,0,5], 300, 110)) || 'NaN');
  t('Viele Punkte bleiben im Rahmen', () => {
    // Ueber den DOM statt ueber eine Textsuche: die Punkte sind seit v47 Striche der Laenge
    // null, und die Rasterlinien tragen dieselben x1/y1 -- eine Textsuche wuerde beide fangen.
    const vals = Array.from({length:200}, (_,i) => Math.sin(i)*50+80);
    const d = document.createElement('div');
    d.innerHTML = lineChart(vals, 300, 110);
    const zahlen = [...d.querySelectorAll('line[stroke-width="5.2"]')].map(l => +l.getAttribute('x1'));
    if (zahlen.length !== 200) return 'erwartet 200 Punkte, gefunden ' + zahlen.length;
    return zahlen.every(x => x >= 0 && x <= 300) || 'Punkt ausserhalb';
  });

  // ---- Der Stretch auf dem PC (Karls Meldung 28.08.2026) ----
  // 🔴 Die eigentliche Pruefung: nicht „steht das Attribut da", sondern „ist der Punkt
  // rund". Gemessen wird das GEZEICHNETE Ergebnis in einem absichtlich breiten Kasten --
  // 900 px fuer eine 300 Einheiten breite Flaeche sind fast das Dreifache in der Waagerechten.
  // ⚠️ Was hier NICHT geprueft werden kann: wie breit der gezeichnete Punkt am Ende ist.
  // getBoundingClientRect() liefert bei SVG-Formen die Geometrie OHNE Strich -- ein Punkt aus
  // reiner Kappe misst dort 0. Statt einer Messung, die das Falsche misst, wird deshalb die
  // Ursache gemessen (die Dehnung) und die Gegenmassnahme geprueft (die Ausnahme, unten).
  t('Die Flaeche wird waagerecht wirklich gedehnt -- deshalb die Ausnahme', () => {
    const box = document.createElement('div');
    box.style.cssText = 'position:fixed;left:0;top:0;width:900px';
    box.innerHTML = lineChart([70,80,75], 300, 110, {einheit:'kg'});
    document.body.appendChild(box);
    const m = box.querySelector('svg').getScreenCTM();
    document.body.removeChild(box);
    if (!m) return 'keine Abbildung';
    const quer = m.a / m.d;   // waagerechter zu senkrechtem Massstab
    // Ohne die Ausnahme waere JEDE Strichstaerke genau um diesen Faktor breiter als hoch --
    // genau das hat Karl auf dem PC als „stretched" gesehen.
    return (quer > 2) || 'erwartet deutliche Dehnung, gemessen ' + quer.toFixed(2);
  });
  // 🔴 Eine Fuellung laesst sich von der Dehnung nicht ausnehmen. Solange die Punkte
  // <circle> waren, half kein Attribut -- sie wurden zu Ellipsen. Diese Pruefung haelt fest,
  // dass in der Flaeche ueberhaupt nichts Gefuelltes mehr steht ausser dem Verlauf darunter.
  t('Keine gefuellten Punkte mehr in der Kurve', () => {
    const d = document.createElement('div');
    d.innerHTML = lineChart([70,80,75], 300, 110);
    const kreise = d.querySelectorAll('.chart-plot circle, .chart-plot ellipse, .chart-plot rect');
    return kreise.length === 0 || kreise.length + ' gefuellte Form(en) in der Kurve';
  });
  t('Auch die Linie und das Raster sind von der Dehnung ausgenommen', () => {
    const d = document.createElement('div');
    d.innerHTML = lineChart([70,80,75], 300, 110);
    const striche = [...d.querySelectorAll('.chart-plot line, .chart-plot path[stroke]')];
    const ohne = striche.filter(el => el.getAttribute('vector-effect') !== 'non-scaling-stroke');
    return ohne.length === 0
      || ohne.length + ' Strich(e) ohne non-scaling-stroke: ' + ohne.map(e => e.tagName).join(', ');
  });

  // ---- Erinnerung ans Wiegen auf der Startseite (Karls Ansage 28.08.2026) ----
  t('Startseite erinnert ans Wiegen, solange heute nichts eingetragen ist', () => {
    // ⚠️ Ohne `session` zeigt render() die Anmeldeseite statt der Startseite.
    const vorher = profile.weights, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.weights = [{date: Date.now() - 3*864e5, kg: 79}];
    view = 'home'; render();
    const h = app.innerHTML;
    profile.weights = vorher; session = sV;
    if (!h.includes('Heute wiegen')) return 'keine Erinnerung';
    if (!h.includes('data-act="addweight"')) return 'kein Eintragen-Knopf';
    if (!h.includes('id="wInput"')) return 'kein Eingabefeld';
    return true;
  });
  /* ================= v0.074 · ein Hauptknopf je Bildschirm (06.09.2026) =================
     Karls Checkliste vom 06.09. (Reel @agenticmatt, Hick's Law). Vorher konnten auf der
     Startseite VIER gruene `btn primary` gleichzeitig stehen.
     🔴 Diese Pruefungen bauen bewusst den SCHLIMMSTEN Zustand nach -- laufendes Training,
     heutiger Plan, Wiege-Erinnerung und Essens-Erinnerung auf einmal. Nur in dem Zustand
     ist der Fehler ueberhaupt sichtbar; in jedem einzelnen fuer sich war nie etwas falsch. */
  /* \u2705 11.09.2026: die Startseite ist in ZWEI Reiter zerfallen (Karls Ansage: "der erste
     wird jetzt ein Home Button da sieht man die widgets"). Der Hauptknopf-Gedanke gilt
     seitdem je Seite -- `vollesHaus` baut deshalb die Seite, nach der gefragt wird.
     \u26a0\ufe0f Ohne den Parameter waere der Unterschied stillschweigend verschwunden: die
     Pruefungen haetten weiter EINE Seite angesehen und die andere nie. */
  const vollesHaus = (fn, welche) => {
    const sV = session, aV = active, wV = profile.weights, eV = profile.erinnerungen,
          mV = profile.meals, pV = programs, prV = profile.progIdx;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    // Ein laufendes Training, ein Plan fuer HEUTE, nichts gewogen, nichts gegessen.
    const heute = todayIdx();
    programs = [neuerPlan('Prueflauf', [{name:'Prueftag', day:heute, exercises:[{name:'Kniebeuge', sets:3}]}])];
    profile.progIdx = 0; bindPlans();
    active = {id:'a1', date: Date.now()-600000, planName:'Prueftag', exercises:[{name:'Kniebeuge', sets:[{weight:60, reps:5, done:true}]}]};
    profile.weights = [{date: Date.now()-3*864e5, kg:79}];
    profile.meals = [];
    profile.erinnerungen = {wiegen:true, essen:true, ts:Date.now()};
    let h;
    if (welche === 'beide') {
      view = 'home'; render(); h = app.innerHTML;
      view = 'training'; render(); h += app.innerHTML;
    } else {
      view = welche || 'training'; render(); h = app.innerHTML;
    }
    session = sV; active = aV; profile.weights = wV; profile.erinnerungen = eV;
    profile.meals = mV; programs = pV; profile.progIdx = prV; bindPlans();
    view = 'home'; render();
    return fn(h);
  };
  /* v0.147: orange Knöpfe der Startseite tragen dazu `atmet` -- gezählt wird jeder `btn primary`, auch mit Zusatz. */
  const zaehlePrimary = (h) => (h.match(/class="btn primary(?: [^"]*)?"/g) || []).length;

  t('Startseite zeigt hoechstens EINEN gruenen Hauptknopf', () => {
    return vollesHaus(h => {
      const n = zaehlePrimary(h);
      if (n === 0) return 'gar kein Hauptknopf - dann fuehrt die Seite niemanden';
      return n === 1 || n + ' gruene Knoepfe gleichzeitig';
    });
  });
  /* ⚠️ Die wichtigere Haelfte: der Fehler laesst sich auch "beheben", indem man die
     anderen Knoepfe einfach weglaesst. Das waere schlechter als vorher. */
  /* \u26a0\ufe0f Seit dem 11.09.2026 ueber BEIDE Seiten: Fortsetzen und Starten stehen auf
     "Training", Wiegen und Essen auf "Home". Die Frage bleibt dieselbe -- **keiner der
     Knoepfe darf beim Zuruecksstufen verschwunden sein**, sie sollen nur leiser sein. */
  t('Die zurueckgestuften Knoepfe sind weiterhin da, nur leiser', () => {
    return vollesHaus(h => {
      for (const k of ['data-act="resume"', 'data-startplan=', 'data-act="addweight"'])
        if (!h.includes(k)) return 'weg statt leise: ' + k;
      return true;
    }, 'beide');
  });
  // Die Rangfolge ist die Antwort auf "was soll der Nutzer als Naechstes tun?".
  t('Bei laufendem Training ist Fortsetzen der gruene Knopf', () => {
    return vollesHaus(h => {
      const i = h.indexOf('class="btn primary"');
      const j = h.indexOf('data-act="resume"');
      if (i < 0 || j < 0) return 'Fortsetzen oder Hauptknopf fehlt';
      // Der gruene Knopf und `resume` muessen derselbe sein: gleiches Element.
      return (j > i && j - i < 120) || 'der gruene Knopf ist nicht Fortsetzen';
    }, 'training');
  });
  /* \u2705 Und die Gegenseite, neu am 11.09.2026: auf "Home" ist der gruene Knopf das
     Wiegen. Ohne diese Pruefung waere nach der Aufteilung nur noch EINE der zwei Seiten
     auf ihren Hauptknopf hin geprueft -- und die andere haette stillschweigend zwei
     gruene Knoepfe bekommen koennen. */
  /* v0.147 (Karl: „wenn training durch ist oder heute keine training ist dan sollen die buttons beide orange sein"):
     steht ein Trainings-Knopf auf Home, ist ER der orange -- bei laufender Einheit also Fortsetzen, das Wiegen grau.
     Bis v0.146 hiess die Pruefung „Auf Home ist Wiegen der gruene Knopf". */
  t('Auf Home ist bei laufendem Training Fortsetzen der orange Knopf', () => {
    return vollesHaus(h => {
      const i = h.indexOf('class="btn primary');
      const j = h.indexOf('data-act="resume"');
      if (i < 0 || j < 0) return 'Fortsetzen oder Hauptknopf fehlt';
      return (j > i && j - i < 120) || 'der orange Knopf ist nicht Fortsetzen';
    }, 'home');
  });
  t('Auf Home steht nur EIN gruener Knopf', () => {
    return vollesHaus(h => zaehlePrimary(h) === 1 || zaehlePrimary(h) + ' gruene Knoepfe', 'home');
  });
  t('Ohne laufendes Training ist Starten der gruene Knopf', () => {
    const sV = session, aV = active, pV = programs, prV = profile.progIdx,
          eV = profile.erinnerungen, wV = profile.weights;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    programs = [neuerPlan('Prueflauf', [{name:'Prueftag', day:todayIdx(), exercises:[{name:'Kniebeuge', sets:3}]}])];
    profile.progIdx = 0; bindPlans();
    active = null;
    profile.weights = [{date: Date.now()-3*864e5, kg:79}];
    profile.erinnerungen = {wiegen:true, essen:true, ts:Date.now()};
    view = 'training'; render();          // 11.09.2026: das Training sitzt auf dem zweiten Reiter
    const h = app.innerHTML;
    session = sV; active = aV; programs = pV; profile.progIdx = prV;
    profile.erinnerungen = eV; profile.weights = wV; bindPlans(); view = 'home'; render();
    if (zaehlePrimary(h) !== 1) return zaehlePrimary(h) + ' gruene Knoepfe';
    const i = h.indexOf('class="btn primary"'), j = h.indexOf('data-startplan=');
    return (j > i && j - i < 120) || 'der gruene Knopf ist nicht Starten';
  });
  /* 🔴 „Nochmal starten" verwarf bis v0.146 die laufende Einheit samt Saetzen mit EINEM Tipp. v0.147 Zweimal-Tippen,
     seit v0.149 das Fenster (Karl: „Ja, auch das Fenster"). */
  t('Nochmal starten verwirft eine laufende Einheit erst nach dem Ja im Fenster', () => {
    const aV = active, pV = programs, prV = profile.prog, vV = view;
    try {
      programs = [neuerPlan('Prueflauf', [{id:'neu-t1', name:'Prueftag', day:todayIdx(), exercises:[{name:'Kniebeuge', sets:3}]}])];
      profile.prog = programs[0].id; bindPlans();
      active = {id:'lauf1', date: Date.now()-600000, planName:'Prueftag',
                exercises:[{name:'Kniebeuge', sets:[{weight:60, reps:5, done:true}]}]};
      const b = document.createElement('button');
      b.setAttribute('data-startplan', 'neu-t1'); b.textContent = 'x';
      document.body.appendChild(b);
      b.click(); b.remove();
      if (!active || active.id !== 'lauf1') return 'schon der Tipp auf Starten hat die laufende Einheit ersetzt';
      const m = document.getElementById('modal'), ja = m.querySelector('[data-act="verwerfen:ja"]');
      if (!m.classList.contains('show') || !ja) return 'kein Fenster mit der Frage';
      ja.click();
      return (!!active && active.id !== 'lauf1') || 'nach dem Ja nicht neu gestartet';
    } finally {
      closeModal(); active = aV; programs = pV; profile.prog = prV; bindPlans(); view = vV; render();
    }
  });
  /* 🔴 v0.149 (Karl: „auswählen und dann nochmal ein fenster welches fragt"): Umwaehlen bei laufender Einheit
     verwarf sie bis v0.148 mit EINEM Tipp, samt Saetzen. */
  t('Auswaehlen bei laufender Einheit fragt erst in einem Fenster', () => {
    const aV = active, pV = programs, prV = profile.prog, vV = view;
    try {
      programs = [neuerPlan('Plan A', [{id:'wa-t1', name:'Tag A', day:todayIdx(), exercises:[{name:'Kniebeuge', sets:3}]}]),
                  neuerPlan('Plan B', [])];
      profile.prog = programs[0].id; bindPlans();
      active = {id:'lauf2', date: Date.now()-600000, planName:'Tag A',
                exercises:[{name:'Kniebeuge', sets:[{weight:60, reps:5, done:true}]}]};
      const b = document.createElement('button');
      b.setAttribute('data-useprog', programs[1].id); b.textContent = 'x';
      document.body.appendChild(b); b.click(); b.remove();
      if (!active || active.id !== 'lauf2') return 'schon der Tipp auf Auswaehlen hat die Einheit verworfen';
      if (profile.prog !== programs[0].id) return 'umgewaehlt, ohne zu fragen';
      const m = document.getElementById('modal'), ja = m.querySelector('[data-act="verwerfen:ja"]');
      if (!m.classList.contains('show') || !ja) return 'kein Fenster mit der Frage';
      ja.click();
      if (profile.prog !== programs[1].id) return 'nach dem Ja nicht umgewaehlt';
      return active === null || 'nach dem Ja laeuft die alte Einheit noch';
    } finally {
      closeModal(); active = aV; programs = pV; profile.prog = prV; bindPlans(); view = vV; render();
    }
  });
  /* 🔴 v0.161: das Gewicht vom letzten Mal steht beim Start schon in jedem Satz. Damit galt jede Uebung als trainiert. */
  t('Beenden zaehlt nur Gemachtes, nicht das vorbelegte Gewicht', () => {
    const aV = active, sV = sessions, profV = JSON.parse(JSON.stringify(profile)), vV = view, pV = programs;
    try {
      const pl = {id:'vb', name:'VB', day:0, warmup:true, exercises:[{id:'a',name:'Bankdrücken',sets:3,vol:'high'},{id:'b',name:'Kniebeuge',sets:3,vol:'high'},{id:'c',name:'Dips (Brust)',sets:2,vol:'high'}]};
      sessions = [{id:'vb0', date:Date.now()-5*864e5, planName:'VB', xp:0, entries:['Bankdrücken','Kniebeuge','Dips (Brust)'].map(n =>
        ({name:n, soll:3, sets:[1,2,3].map(() => ({weight:60, reps:10, done:true}))}))}];
      startWorkout(pl);
      active.exercises[0].sets.forEach(x => { x.reps = 10; x.done = true; });
      active.exercises[2].sets[1].weight = '62.5';              // getippt, Haken vergessen: zaehlt weiter (27.08.)
      const b = document.createElement('button'); b.dataset.addset = '1'; document.body.appendChild(b); b.click(); b.remove();
      finishWorkout(); closeModal();
      const l = sessions[sessions.length-1], txt = l.entries.map(e => e.name + ':' + e.sets.length).join(' ');
      if (txt !== 'Bankdrücken:4 Dips (Brust):1') return txt;
      return !JSON.stringify(l).includes('"vor"') || 'Hilfsfeld landet im Verlauf';
    } finally { active = aV; sessions = sV; profile = profV; programs = pV; bindPlans(); endRest(); save(); view = vV; render(); }
  });
  t('Lieblingsuebungen verdraengen keinen Muskel und stehen nicht am falschen Tag', () => {
    const profV = JSON.parse(JSON.stringify(profile));
    try {
      profile.vol = 'high';
      for (const f of [['Schrägbankdrücken'], FAVPOOL.push, Object.values(FAVPOOL).flat()]) { profile.favs = f;
        for (const k of ['push','pull','legs','upper','chest','arms']) {
          const n = pickExercises(k), hat = new Set(n.flatMap(x => muskelnVon(x).p)), soll = DAYPOOL[k].flatMap(x => muskelnVon(x).p);
          if (n.length !== 6 || new Set(n).size !== 6) return k + ': ' + n.join(', ');
          if (soll.some(c => !hat.has(c))) return k + ' ohne ' + soll.find(c => !hat.has(c)) + ': ' + n.join(', ');
          if (n.some(x => !muskelnVon(x).p.some(c => soll.includes(c)))) return k + ' mit fremder Uebung: ' + n.join(', ');
        } }
      return true;
    } finally { profile = profV; }
  });
  /* v0.161: die Seite „Training bearbeiten" mit „Fertig" ist weg, gespeichert wird beim Aendern und beim Reiterwechsel. */
  t('Planseite: Aendern, dann Reiter wechseln, nichts geht verloren', () => {
    const pV = programs, prV = profile.prog, vV = view, eV = editProgId, aV = active, seV = session;
    try {
      active = null; session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
      programs = [neuerPlan('R', [{id:'r1',name:'A',day:0,exercises:[{id:'x',name:'Kniebeuge',sets:3}]},{id:'r2',name:'B',day:1,exercises:[{id:'y',name:'Rudern',sets:3}]}])];
      profile.prog = editProgId = programs[0].id; bindPlans(); editPlanId = 'r1'; view = 'plans'; render();
      const im = q => document.querySelector('#rangblatt ' + q);
      app.querySelector('[data-planopen="0"]').click();
      im('[data-ue="s:1"]') || im('[data-uestufe="eigen"]').click();
      im('[data-ue="s:1"]').click(); im('[data-ue="s:1"]').click();
      im('[data-ue="lo:-1"]').click();                          // Wdh frei: 8-12 -> 7-12
      im('[data-act="uezu"]').click();
      app.querySelector('[data-act="addex"]').click();          // namenlos, beim Zuklappen wieder weg
      im('[data-act="uezu"]').click();
      app.querySelector('[data-editplan="r2"]').click();
      /* Tauschen ersetzt genau diese Uebung, Loeschen erst beim zweiten Tipp und nur diese. */
      const r2 = () => DB.get('programs', [])[0].plans[1].exercises;
      app.querySelector('[data-act="library"]').click(); document.querySelector('[data-libadd^="Bankdr"]').click();
      app.querySelector('[data-planopen="0"]').click();
      im('[data-act="uetauschen"]').click(); document.querySelector('[data-libadd^="Schr"]').click();
      if (r2().length !== 2 || r2()[0].id !== 'y' || r2()[0].sets !== 3 || !r2()[0].name.startsWith('Schr') || !r2()[1].name.startsWith('Bankdr')) return 'Tauschen: ' + JSON.stringify(r2());
      im('[data-act="uetauschen"]').click(); document.querySelector('#modal [data-act="closemodal"]').click();
      im('[data-delex]').click(); if (r2().length !== 2) return 'ein Tipp loescht schon';
      im('[data-delex]').click(); if (r2().length !== 1 || !r2()[0].name.startsWith('Bankdr')) return 'Loeschen: ' + JSON.stringify(r2());
      programs[0].plans[1].exercises = [{id:'y',name:'Rudern',sets:3}]; save();
      const g = DB.get('programs', [])[0].plans;
      if (editPlanId !== 'r2') return 'Reiter nicht gewechselt';
      return (g[0].exercises.length === 1 && g[0].exercises[0].sets === 5 && g[0].exercises[0].vol === '7-12' && g[1].exercises[0].name === 'Rudern') || JSON.stringify(g);
    } finally { programs = pV; profile.prog = prV; editProgId = eV; editPlanId = null; planOffen = null; planKopfOffen = false; active = aV; session = seV; bindPlans(); save(); view = vV; render(); }
  });
  /* v0.158 (Karl: „habe gerade alle plaene geloescht ... aufeinmal war wieder ein plan da"). */
  t('Letzten Plan loeschen: keiner kommt zurueck, auch nicht ueber den Abgleich, Einheiten bleiben', () => {
    const aV = active, pV = programs, profV = JSON.parse(JSON.stringify(profile)), sV = sessions, vV = view;
    try {
      active = null; programs = [neuerPlan('Letzter', [{id:'lp-t1', name:'Tag', day:0, exercises:[{name:'Kniebeuge', sets:3}]}])];
      const alt = JSON.parse(JSON.stringify(programs));
      profile.prog = programs[0].id; bindPlans();
      sessions = [{id:'lp-s1', date:Date.now()-864e5, planName:'Tag', exercises:[]}];
      const b = document.createElement('button');
      b.setAttribute('data-delprog', programs[0].id); document.body.appendChild(b);
      b.click(); if (programs.length !== 1) return 'schon der erste Tipp hat geloescht';
      b.click(); b.remove();
      if (programs.length) return 'der letzte Plan laesst sich nicht loeschen';
      view = 'home'; render(); view = 'training'; render(); view = 'plans'; render();
      if (programs.length) return 'beim Anzeigen kam ein Plan dazu: ' + programs[0].name;
      const leer = JSON.parse(JSON.stringify(appDataBlob()));
      // anderes Geraet, das den Plan noch hat: der geloeschte Stand gewinnt, nichts kommt dazu
      loadBlob(blobsZusammen(leer, {programs:alt, plans:alt[0].plans, sessions, profile:{xp:0}}).blob);
      if (programs.length) return 'der Abgleich hat wieder einen Plan angelegt: ' + programs[0].name;
      return sessions.some(x => x.id === 'lp-s1') || 'die Einheit ist mit dem Plan verschwunden';
    } finally {
      active = aV; programs = pV; profile = profV; sessions = sV; bindPlans(); save(); view = vV; render();
    }
  });
  t('Aktuellen Plan loeschen bei laufender Einheit fragt erst in einem Fenster', () => {
    const aV = active, pV = programs, prV = profile.prog, vV = view;
    try {
      programs = [neuerPlan('Plan A', [{id:'lw-t1', name:'Tag A', day:0, exercises:[{name:'Kniebeuge', sets:3}]}])];
      profile.prog = programs[0].id; bindPlans();
      active = {id:'lauf3', date: Date.now()-600000, planName:'Tag A',
                exercises:[{name:'Kniebeuge', sets:[{weight:60, reps:5, done:true}]}]};
      const b = document.createElement('button');
      b.setAttribute('data-delprog', programs[0].id); document.body.appendChild(b);
      b.click(); b.click(); b.remove();
      if (!active || programs.length !== 1) return 'ohne Fenster geloescht';
      const m = document.getElementById('modal'), ja = m.querySelector('[data-act="verwerfen:ja"]');
      if (!m.classList.contains('show') || !ja) return 'kein Fenster mit der Frage';
      ja.click();
      return (active === null && programs.length === 0) || 'nach dem Ja nicht geloescht';
    } finally {
      closeModal(); active = aV; programs = pV; profile.prog = prV; bindPlans(); save(); view = vV; render();
    }
  });
  /* 🔴 v0.150: der geteilte Link traegt den Absender („von Tim"). Nur den Benutzernamen -- die Mail-Adresse darf nie
     hinein, auch nicht als Ersatz, wenn kein Benutzername da ist. */
  t('Der geteilte Link traegt den Benutzernamen, nie die Mail-Adresse', () => {
    const sV = session;
    try {
      const pr = neuerPlan('Prueflauf', [{name:'Prueftag', day:0, exercises:[{name:'Kniebeuge', sets:3}]}]);
      // beide Link-Formen: v4 (gepackt, Nutzlast) und v2 (Ersatz fuer alte Browser)
      const lies = () => JSON.stringify(planNutzlast(pr)) + b64dec(planCode(pr));
      session = {user:{id:'test', email:'geheim.adresse@example.org'}, username:'Tim', expires_at: Date.now()+3600e3, access_token:'x'};
      const mit = lies();
      if (mit.split('"Tim"').length !== 3) return 'der Benutzername fehlt in einer der beiden Link-Formen';
      session = {user:{id:'test', email:'geheim.adresse@example.org'}, expires_at: Date.now()+3600e3, access_token:'x'};
      const ohne = lies();
      return (mit + ohne).indexOf('geheim') < 0 || 'die Mail-Adresse steht im Link';
    } finally { session = sV; }
  });
  /* 🔴 v0.152: „Plan erstellen" im Assistenten macht den neuen Plan zum aktuellen und verwarf dabei eine laufende
     Einheit ohne Rueckfrage. Seit „+ Neuen Plan anlegen" immer ueber den Assistenten geht, liegt der Weg naeher. */
  t('Plan erstellen im Assistenten verwirft eine laufende Einheit erst nach dem Ja im Fenster', () => {
    const aV = active, pV = programs, vV = view, dV = obDraft, profV = JSON.parse(JSON.stringify(profile));
    try {
      programs = [neuerPlan('Plan A', [{id:'as-t1', name:'Tag A', day:todayIdx(), exercises:[{name:'Kniebeuge', sets:3}]}])];
      profile.prog = programs[0].id; profile.onboarded = true; profile.tour = 'fertig'; bindPlans();
      active = {id:'lauf3', date: Date.now()-600000, planName:'Tag A',
                exercises:[{name:'Kniebeuge', sets:[{weight:60, reps:5, done:true}]}]};
      startOnboard(); obDraft.name = 'Neu gebaut';
      const b = document.createElement('button'); b.setAttribute('data-act', 'ob:finish'); b.textContent = 'x';
      document.body.appendChild(b); b.click(); b.remove();
      if (!active || active.id !== 'lauf3') return 'schon der Tipp auf Plan erstellen hat die Einheit verworfen';
      if (programs.length !== 1) return 'Plan angelegt, ohne zu fragen';
      const m = document.getElementById('modal'), ja = m.querySelector('[data-act="verwerfen:ja"]');
      if (!m.classList.contains('show') || !ja) return 'kein Fenster mit der Frage';
      ja.click();
      if (programs.length !== 2) return 'nach dem Ja kein neuer Plan';
      return active === null || 'nach dem Ja laeuft die alte Einheit noch';
    } finally {
      closeModal(); active = aV; programs = pV; profile = profV; obDraft = dV; bindPlans(); view = vV; render();
    }
  });

  /* ================= v0.074 · die Bestenliste ueberlebt den Kaltstart =================
     Reel @lincolndevine, Punkt 3: "Bildschirme oeffnen leer". */
  const mitGemerkter = (wert, fn) => {
    const alt = localStorage.getItem('gymlog:bestenliste');
    try {
      if (wert === undefined) localStorage.removeItem('gymlog:bestenliste');
      else localStorage.setItem('gymlog:bestenliste', JSON.stringify(wert));
      return fn();
    } finally {
      if (alt === null) localStorage.removeItem('gymlog:bestenliste');
      else localStorage.setItem('gymlog:bestenliste', alt);
    }
  };
  t('Eine gemerkte Liste kommt beim Start zurueck', () => {
    return mitGemerkter([{user_id:'x', name:'Karl', xp:1200}], () => {
      const g = gemerkteBestenliste();
      return (Array.isArray(g) && g.length === 1 && g[0].name === 'Karl') || 'nichts zurueckbekommen';
    });
  });
  /* 🔴 Der eigentliche Grund fuer die Pruefung: `false` heisst "die Tabelle fehlt" und
     `null` heisst "gerade nicht erreichbar". Beides sind Aussagen ueber DIESEN Moment.
     Ein gespeichertes `false` wuerde beim naechsten Start "noch nicht eingerichtet"
     behaupten, ohne je gefragt zu haben -- und Karl zu einem SQL schicken, das laengst lief. */
  t('Ein gemerktes "Tabelle fehlt" wird beim Start NICHT geglaubt', () => {
    return mitGemerkter(false, () => gemerkteBestenliste() === null || 'false ueberlebt den Start');
  });
  t('Muell im Speicher fuehrt nicht zu einer kaputten Liste', () => {
    return mitGemerkter({kaputt:true}, () => gemerkteBestenliste() === null || 'Objekt durchgelassen');
  });
  t('Ohne gemerkte Liste faengt der Start bei null an', () => {
    return mitGemerkter(undefined, () => gemerkteBestenliste() === null || 'nicht null');
  });
  // ⚠️ Der Einbau, nicht nur das Teil: die Startzeile muss die Funktion auch benutzen.
  t('Die Startzeile benutzt gemerkteBestenliste()', () => {
    const q = document.documentElement.innerHTML;
    return /let bestenliste\s*=\s*gemerkteBestenliste\(\)/.test(q)
      || 'bestenliste wird beim Start nicht aus dem Geraet geholt';
  });
  /* 🔴 Die Liste enthaelt Namen ANDERER Leute und haengt am Konto. Bleibt sie beim
     Abmelden liegen, sieht der Naechste an diesem Geraet die Liste des Vorigen.
     (Dieselbe Bauform wie die Push-Anmeldung, gefunden am 30.08.2026.) */
  /* 🔴 Diese Pruefung hing bis zum 06.09.2026 abends an `kontoDatenRaeumen()`. Der
     Fund-Sucher hat nachgezaehlt: `clearSession()` wird SIEBENMAL gerufen,
     `kontoDatenRaeumen()` nur viermal -- drei Wege loeschten die Anmeldung, ohne die
     Liste, darunter das abgelaufene Token. Das Raeumen ist deshalb nach `clearSession()`
     umgezogen, und diese Pruefung mit. */
  t('Jedes Loeschen der Anmeldung raeumt die gemerkte Bestenliste', () => {
    const alt = localStorage.getItem('gymlog:bestenliste'), bV = bestenliste, sV = session;
    try {
      localStorage.setItem('gymlog:bestenliste', JSON.stringify([{user_id:'fremd', name:'Jemand', xp:9}]));
      bestenliste = [{user_id:'fremd', name:'Jemand', xp:9}];
      clearSession();
      if (localStorage.getItem('gymlog:bestenliste') !== null) return 'die Liste liegt noch im Geraet';
      return bestenliste === null || 'die Liste steht noch im Speicher der Sitzung';
    } finally {
      bestenliste = bV; session = sV; DB.set('session', sV);
      if (alt === null) localStorage.removeItem('gymlog:bestenliste');
      else localStorage.setItem('gymlog:bestenliste', alt);
    }
  });
  /* ⚠️ Der Einbau, nicht nur das Teil: das Raeumen muss in der Funktion stehen, durch die
     ALLE Wege gehen. Steht es in einer, die nur manche Wege nehmen, ist die Luecke zurueck
     -- und sie ist wieder still. */
  t('Das Raeumen sitzt in clearSession, nicht in einem Nebenweg', () => {
    const q = window.APP_QUELLE;
    const i = q.indexOf('function clearSession()');
    if (i < 0) return 'clearSession nicht gefunden';
    const koerper = q.slice(i, i + 1400);
    return /removeItem\('gymlog:' \+ BESTEN_KEY\)/.test(koerper)
      || 'clearSession raeumt die Bestenliste nicht';
  });
  /* 🔴 Sagt der Server "die Tabelle gibt es nicht", muss die gemerkte Liste weg. Sonst
     zeigt die App nach dem Auffrischen "noch nicht eingerichtet" und beim naechsten
     Kaltstart wieder die alte Liste -- sie widerspraeche sich selbst, je nachdem wann
     man hinsieht. */
  t('Fehlt die Tabelle, fliegt auch die gemerkte Liste raus', () => {
    const q = window.APP_QUELLE;
    const i = q.indexOf('async function bestenlisteAuffrischen');
    if (i < 0) return 'bestenlisteAuffrischen nicht gefunden';
    /* 14.09.2026: hier stand `q.slice(i, i + 1800)` -- feste Zeichen statt des echten Rumpfs.
       Eine Zeile mehr im Merken-Zweig (v0.107) schob `rows === false` hinter die Grenze, und
       die Pruefung meldete "wird nicht behandelt", obwohl nichts fehlte. Dieselbe Bauform wie
       die 1200 Zeichen der Datenschutz-Pruefung am 11.09. -- nur falsch rot statt falsch gruen.
       Jetzt bis zur naechsten Funktion. */
    const ende = q.indexOf('\nasync function ', i + 10);
    const koerper = q.slice(i, ende < 0 ? i + 4000 : ende);
    if (!/rows === false/.test(koerper)) return 'der Fall "Tabelle fehlt" wird nicht behandelt';
    return /rows === false[^;]*removeItem/.test(koerper.replace(/\s+/g, ' '))
      || 'bei fehlender Tabelle bleibt die alte Liste liegen';
  });

  /* ================= v0.074 · "Ohne Netz" wird sichtbar =================
     Reel @lincolndevine, Punkt 5. Offline konnte die App laengst -- man sah es nur nicht. */
  const mitNetz = (an, fn) => {
    const urspruenglich = Object.getOwnPropertyDescriptor(Navigator.prototype, 'onLine');
    Object.defineProperty(navigator, 'onLine', {get: () => an, configurable: true});
    try { return fn(); }
    finally {
      delete navigator.onLine;
      if (urspruenglich) Object.defineProperty(Navigator.prototype, 'onLine', urspruenglich);
    }
  };
  /* 🔴 Fund des Fund-Suchers (06.09.2026, zweiter Lauf): wer das Auffrischen startet, ist
     nicht zwingend derselbe, der unten ankommt. Zwischen den beiden `await` liegen zwei
     Netzrunden -- in der Zeit kann jemand abgemeldet haben, und die eintreffende Antwort
     schrieb die Liste des Vorgaengers seelenruhig zurueck ins Geraet.
     ⚠️ Diese Pruefung baut das Wettrennen echt nach: sie haelt die Antwort an, meldet
     dazwischen ab, und laesst sie dann eintreffen. */
  /* 🔴 13.09.2026: Schalter „In der Bestenliste zeigen" aus. Das Hochschreiben darf dann
     NICHT schreiben, sondern muss die eigene Zeile loeschen -- bei jedem Abgleich. */
  // ➡️ v0.099: zwei Schalter. `spalteFehlt` spielt nach, dass das SQL vom 13.09. noch
  // nicht eingespielt ist: jede Zeile MIT `oeffentlich` wird mit 400 abgelehnt.
  const blBuehne = async (an, freunde, spalteFehlt) => {
    const V = { session, bl: profile.bestenliste, fetch: window.fetch,
                darf: darfSchieben, token: ensureToken };
    const aufrufe = [];
    try {
      session = {user:{id:'ich', email:'a@b.de'}, username:'ich',
                 expires_at: Date.now()+3600e3, access_token:'x'};
      profile.bestenliste = {an, freunde: freunde !== false, ts: 1};
      darfSchieben = () => true; ensureToken = async () => true;
      window.fetch = async (url, opt) => {
        const koerper = opt && opt.body ? JSON.parse(opt.body)[0] : null;
        aufrufe.push({url: String(url), method: (opt && opt.method) || 'GET', koerper});
        if (spalteFehlt && koerper && 'oeffentlich' in koerper)
          return { ok: false, status: 400,
                   json: async () => ({code:'PGRST204', message:"Could not find the 'freunde' column"}) };
        return { ok: true, status: 200, json: async () => [{user_id:'ich'}] };
      };
      await bestenlisteSchieben();
      return aufrufe;
    } finally {
      session = V.session; profile.bestenliste = V.bl; window.fetch = V.fetch;
      darfSchieben = V.darf; ensureToken = V.token;
    }
  };
  await tA('Beide Schalter aus: Hochschreiben loescht die eigene Zeile statt zu schreiben', async () => {
    const a = await blBuehne(false, false);
    // ⚠️ Nur die Bestenliste zaehlt: der Abgleich der Trainingsdaten (gymlog_data) laeuft nebenher.
    if (a.some(x => x.method === 'POST' && x.url.indexOf('gym_bestenliste') >= 0)) return 'es wurde trotzdem geschrieben: ' + JSON.stringify(a);
    return a.some(x => x.method === 'DELETE' && x.url.indexOf('gym_bestenliste?user_id=eq.ich') >= 0)
      || 'keine Loeschung: ' + JSON.stringify(a);
  });
  await tA('Bestenliste an: Hochschreiben schreibt wie bisher, oeffentlich', async () => {
    const a = await blBuehne(true, true);
    const p = a.find(x => x.method === 'POST' && x.url.indexOf('gym_bestenliste') >= 0);
    return (p && p.koerper.oeffentlich === true && p.koerper.freunde === true)
      || 'nicht oeffentlich geschrieben: ' + JSON.stringify(a);
  });
  // 🔴 Ohne `oeffentlich:false` im Koerper setzt die Datenbank die Voreinstellung -- true.
  await tA('Nur Freunde: die Zeile geht mit oeffentlich=false hoch', async () => {
    const a = await blBuehne(false, true);
    const p = a.find(x => x.method === 'POST' && x.url.indexOf('gym_bestenliste') >= 0);
    return (p && p.koerper.oeffentlich === false && p.koerper.freunde === true)
      || 'falsches Kennzeichen: ' + JSON.stringify(a);
  });
  await tA('SQL fehlt, beide an: zweiter Versuch ohne die neuen Spalten', async () => {
    const a = await blBuehne(true, true, true);
    const posts = a.filter(x => x.method === 'POST' && x.url.indexOf('gym_bestenliste') >= 0);
    return (posts.length === 2 && !('oeffentlich' in posts[1].koerper))
      || 'kein Rueckweg: ' + JSON.stringify(posts);
  });
  // 🔴 Der gefaehrliche Fall: ohne Spalte waere eine Zeile OEFFENTLICH. Wer "nur Freunde"
  // gewaehlt hat, darf dann nicht ohne Kennzeichen geschrieben werden, sondern wird geloescht.
  await tA('SQL fehlt, nur Freunde an: Zeile wird geloescht, nicht oeffentlich geschrieben', async () => {
    const a = await blBuehne(false, true, true);
    const posts = a.filter(x => x.method === 'POST' && x.url.indexOf('gym_bestenliste') >= 0);
    if (posts.some(x => !('oeffentlich' in x.koerper))) return 'ohne Kennzeichen geschrieben -> oeffentlich';
    return a.some(x => x.method === 'DELETE' && x.url.indexOf('gym_bestenliste') >= 0)
      || 'nicht geloescht: ' + JSON.stringify(a);
  });
  t('Bestenliste: beide Schalter wandern beim Abgleich als Paar', () => {
    const a = blob({profile:{xp:0, weights:[], bestenliste:{an:true, freunde:true, ts:100}}});
    const b = blob({profile:{xp:0, weights:[], bestenliste:{an:false, freunde:false, ts:500}}});
    const e = blobsZusammen(a, b).blob.profile.bestenliste;
    return (e && e.an === false && e.freunde === false) || JSON.stringify(e);
  });
  t('Bestenliste ist ohne Einstellung eingeschaltet (Voreinstellung an)', () => {
    const V = profile.bestenliste;
    try { profile.bestenliste = undefined; return bestenlisteAn() === true || 'aus'; }
    finally { profile.bestenliste = V; }
  });
  /* 🔴 13.09.2026: "Alles zuruecksetzen" baute das Profil neu und behielt nur `theme`.
     Die Bestenlisten-Schalter sind ein Widerspruch, kein Fortschritt -- ein Reset darf sie
     nicht still auf "an" stellen. Gespielt wird der echte Doppelklick auf den echten Knopf. */
  t('Alles zuruecksetzen laesst die Bestenlisten-Schalter stehen', () => {
    const V = { view, session, programs, sessions, profile, settings, active, dirty,
                fetch: window.fetch, auf: bestenlisteAuffrischen };
    const speicher = {};
    ['session','programs','sessions','profile','settings','active','dirty']
      .forEach(k => speicher[k] = localStorage.getItem('gymlog:' + k));
    try {
      window.fetch = async () => ({ ok: true, status: 200, json: async () => [] });
      bestenlisteAuffrischen = async () => {};
      session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
      profile = Object.assign({}, profile, {bestenliste:{an:false, freunde:false, ts:777}});
      view = 'settings'; render();
      let k = document.querySelector('[data-act="resetall"]');
      if (!k) return 'kein Zuruecksetzen-Knopf';
      k.click();
      k = document.querySelector('[data-act="resetall"]'); if (k) k.click();
      const b = profile.bestenliste;
      if (!(profile.xp === 0)) return 'es wurde gar nicht zurueckgesetzt (xp=' + profile.xp + ')';
      // 14.09.2026: ohne Stempel erfaehrt das andere Geraet nie vom Reset.
      if (!(+profile.resetStand > Date.now() - 60000)) return 'kein Reset-Stempel: ' + profile.resetStand;
      return (b && b.an === false && b.freunde === false && b.ts === 777)
        || 'Schalter nach dem Reset: ' + JSON.stringify(b);
    } finally {
      window.fetch = V.fetch; bestenlisteAuffrischen = V.auf;
      session = V.session; programs = V.programs; sessions = V.sessions; profile = V.profile;
      settings = V.settings; active = V.active; dirty = V.dirty; bindPlans();
      Object.keys(speicher).forEach(k => speicher[k] === null
        ? localStorage.removeItem('gymlog:' + k) : localStorage.setItem('gymlog:' + k, speicher[k]));
      view = V.view; render();
    }
  });

  await tA('Abmelden waehrend des Auffrischens schreibt nichts zurueck', async () => {
    const sV = session, bV = bestenliste, zV = bestenlisteZuletzt;
    const holenV = bestenlisteHolen, schiebenV = bestenlisteSchieben;
    const alt = localStorage.getItem('gymlog:bestenliste');
    let loesen;
    try {
      session = {user:{id:'alt'}, expires_at: Date.now()+3600e3, access_token:'x'};
      bestenlisteSchieben = async () => {};
      bestenlisteHolen = () => new Promise(f => { loesen = f; });
      const lauf = bestenlisteAuffrischen(true);
      /* ⚠️ Erst den Zyklus durchlassen: `bestenlisteAuffrischen` wartet zuerst auf
         `bestenlisteSchieben()`, und `bestenlisteHolen` wird deshalb erst danach gerufen.
         Ohne dieses Warten ist `loesen` hier noch gar nicht gesetzt. */
      await new Promise(f => setTimeout(f, 0));
      if (typeof loesen !== 'function') return 'das Holen wurde nie gerufen';
      // Mitten im Warten: abmelden. Das raeumt die gemerkte Liste.
      clearSession();
      loesen([{user_id:'alt', name:'Fremder', xp:500}]);
      await lauf;
      const drin = localStorage.getItem('gymlog:bestenliste');
      if (drin !== null) return 'die Liste des Vorgaengers steht wieder im Geraet: ' + drin;
      return bestenliste === null || 'bestenliste ist wieder gefuellt';
    } finally {
      bestenlisteHolen = holenV; bestenlisteSchieben = schiebenV;
      session = sV; DB.set('session', sV); bestenliste = bV; bestenlisteZuletzt = zV;
      if (alt === null) localStorage.removeItem('gymlog:bestenliste');
      else localStorage.setItem('gymlog:bestenliste', alt);
    }
  });

  /* ================= Die gemerkte Bestenliste traegt ihr Alter (14.09.2026) =================
     Ohne Netz bleibt die alte Liste stehen und sah immer frisch aus. Jetzt steht ab einem Tag
     "Stand: …" darunter. Geprueft wird der echte Weg: Auffrischen schreibt den Zeitpunkt, die
     echte Erfolge-Seite zeigt ihn -- nicht nur die Hilfsfunktion. */
  const mitBestenStand = (fn) => {
    const V = { view, session, bliste: bestenliste, stand: bestenlisteStand, auf: bestenlisteAuffrischen,
                zul: bestenlisteZuletzt, holen: bestenlisteHolen, schieben: bestenlisteSchieben };
    const altL = localStorage.getItem('gymlog:bestenliste'), altS = localStorage.getItem('gymlog:bestenlisteStand');
    const zurueck = () => {
      view = V.view; session = V.session; DB.set('session', V.session); bestenliste = V.bliste;
      bestenlisteStand = V.stand; bestenlisteAuffrischen = V.auf; bestenlisteZuletzt = V.zul;
      bestenlisteHolen = V.holen; bestenlisteSchieben = V.schieben;
      altL === null ? localStorage.removeItem('gymlog:bestenliste') : localStorage.setItem('gymlog:bestenliste', altL);
      altS === null ? localStorage.removeItem('gymlog:bestenlisteStand') : localStorage.setItem('gymlog:bestenlisteStand', altS);
      render();
    };
    session = {user:{id:'standtest'}, expires_at: Date.now()+3600e3, access_token:'x'};
    return fn(zurueck);
  };
  const erfolgeText = () => {
    const aufV = bestenlisteAuffrischen; bestenlisteAuffrischen = async () => {};
    try { view = 'erfolge'; render(); } finally { bestenlisteAuffrischen = aufV; }
    const s = document.querySelector('[data-bestenstand]');
    return s ? s.textContent : '';
  };
  await tA('Bestenliste: Auffrischen merkt sich den Zeitpunkt', async () => mitBestenStand(async (zurueck) => {
    try {
      localStorage.removeItem('gymlog:bestenlisteStand'); bestenlisteStand = 0;
      bestenlisteSchieben = async () => {};
      bestenlisteHolen = async () => [{user_id:'standtest', name:'Ich', xp:40}];
      await bestenlisteAuffrischen(true);
      const roh = +DB.get('bestenlisteStand', 0);
      return (roh > Date.now() - 60000 && bestenlisteStand === roh) || 'Zeitpunkt: ' + roh + ' / ' + bestenlisteStand;
    } finally { zurueck(); }
  }));
  t('Bestenliste: frische Liste zeigt keinen Stand', () => mitBestenStand((zurueck) => {
    try {
      bestenliste = [{user_id:'standtest', name:'Ich', xp:40}];
      bestenlisteStand = Date.now() - 3600000;
      return eq(erfolgeText(), '');
    } finally { zurueck(); }
  }));
  t('Bestenliste: ohne Zeitpunkt (aeltere Fassung) wird kein Alter geraten', () => mitBestenStand((zurueck) => {
    try {
      bestenliste = [{user_id:'standtest', name:'Ich', xp:40}];
      bestenlisteStand = 0;
      return eq(erfolgeText(), '');
    } finally { zurueck(); }
  }));
  t('Abmelden raeumt den Zeitpunkt mit der Liste', () => mitBestenStand((zurueck) => {
    try {
      localStorage.setItem('gymlog:bestenlisteStand', String(Date.now()));
      bestenlisteStand = Date.now();
      clearSession();
      return (localStorage.getItem('gymlog:bestenlisteStand') === null && bestenlisteStand === 0)
        || 'Zeitpunkt liegt noch da';
    } finally { zurueck(); }
  }));

  /* ================= Einmal neu fragen bei „JWT issued at future" (14.09.2026) =================
     Supabase-Stoerung seit dem 14.08.: ein frisch erneuerter Schluessel wird abgelehnt, kurz
     danach geht es. Genau DIESE Absage wird einmal wiederholt -- jede andere nicht, und nie
     oefter als einmal. Gebaut mit echten `Response`-Objekten, weil der Neuversuch den Text
     aus einer Kopie liest: ein nachgebautes Objekt ohne `clone` haette ihn nie ausgeloest. */
  const antwort = (status, text) => new Response(text, {status});
  const zukunft = () => antwort(401, '{"code":"PGRST303","message":"JWT issued at future"}');
  const mitSchnellemWarten = async (fn) => { const w = zukunftWartenMs; zukunftWartenMs = 0;
    try { return await fn(); } finally { zukunftWartenMs = w; } };
  await tA('Zukunft-Absage: einmal neu gefragt, dann durch', () => mitSchnellemWarten(async () => {
    let n = 0; const r = await mitZukunftsNeuversuch(async () => (++n === 1 ? zukunft() : antwort(200, '[]')));
    return (n === 2 && r.status === 200) || JSON.stringify({n, status: r.status});
  }));
  await tA('Zukunft-Absage: nur EIN Neuversuch, keine Schleife', () => mitSchnellemWarten(async () => {
    let n = 0; const r = await mitZukunftsNeuversuch(async () => { n++; return zukunft(); });
    return (n === 2 && r.status === 401) || JSON.stringify({n, status: r.status});
  }));
  await tA('Eine andere 401 wird nicht wiederholt', () => mitSchnellemWarten(async () => {
    let n = 0; const r = await mitZukunftsNeuversuch(async () => { n++; return antwort(401, '{"message":"JWT expired"}'); });
    return (n === 1 && r.status === 401) || 'gefragt: ' + n;
  }));
  await tA('Ein Erfolg wird nicht wiederholt', () => mitSchnellemWarten(async () => {
    let n = 0; await mitZukunftsNeuversuch(async () => { n++; return antwort(200, '[]'); });
    return eq(n, 1);
  }));
  await tA('Die Antwort bleibt fuer den Aufrufer lesbar', () => mitSchnellemWarten(async () => {
    const r = await mitZukunftsNeuversuch(async () => antwort(401, '{"message":"JWT expired"}'));
    const j = await r.json();
    return eq(j.message, 'JWT expired');
  }));
  // ---- Der Einbau: die vier Stellen, die mit der Datenbank reden, fragen wirklich nochmal ----
  const mitFetchFolge = async (folge, fn) => {
    const V = { fetch: window.fetch, session, dirty, fehler: bestenlisteSchiebFehler, bl: profile.bestenliste,
                schieben: bestenlisteSchieben };
    const roh = {};
    ['gymlog:lastSync', 'gymlog:dirty', BESITZER_KEY].forEach(k => roh[k] = localStorage.getItem(k));
    let n = 0;
    window.fetch = async () => folge[Math.min(n++, folge.length - 1)]();
    session = {user:{id:'zukunft'}, username:'zukunft', expires_at: Date.now()+3600e3, access_token:'x'};
    profile.bestenliste = {an:true, freunde:true, ts:1};     // sonst waere es ein Loeschen, kein Schreiben
    besitzerSetzen('zukunft');
    try { return await mitSchnellemWarten(() => fn(() => n)); }
    finally {
      window.fetch = V.fetch; session = V.session; DB.set('session', V.session); dirty = V.dirty;
      bestenlisteSchiebFehler = V.fehler; bestenlisteSchieben = V.schieben; profile.bestenliste = V.bl;
      Object.keys(roh).forEach(k => roh[k] === null ? localStorage.removeItem(k) : localStorage.setItem(k, roh[k]));
    }
  };
  const ok200 = (text) => () => antwort(200, text);
  await tA('Einbau: Bestenliste holen fragt nach der Absage nochmal', () =>
    mitFetchFolge([zukunft, ok200('[{"user_id":"a","name":"A","xp":5}]')], async (n) => {
      const rows = await bestenlisteHolen();
      return (Array.isArray(rows) && rows.length === 1 && n() === 2) || JSON.stringify({rows, n: n()});
    }));
  await tA('Einbau: Bestenliste schreiben fragt nach der Absage nochmal', () =>
    mitFetchFolge([zukunft, ok200('')], async (n) => {
      const ok = await bestenlisteSchieben();
      return (ok === true && n() === 2 && bestenlisteSchiebFehler === null)
        || JSON.stringify({ok, n: n(), fehler: bestenlisteSchiebFehler});
    }));
  await tA('Einbau: Cloud holen fragt nach der Absage nochmal', () =>
    mitFetchFolge([zukunft, ok200('[{"data":{"sessions":[]}}]')], async (n) => {
      const res = await cloudPull();
      return (res.ok === true && n() === 2) || JSON.stringify({res, n: n()});
    }));
  await tA('Einbau: Cloud schieben fragt nach der Absage nochmal', () =>
    mitFetchFolge([zukunft, ok200('')], async (n) => {
      bestenlisteSchieben = async () => true;       // die Bestenliste zaehlt hier nicht mit
      const ok = await cloudPush(false);
      return (ok === true && n() === 2) || JSON.stringify({ok, n: n()});
    }));
  await tA('Beim Schliessen wird nicht gewartet', () =>
    mitFetchFolge([zukunft, ok200('')], async (n) => {
      const ok = await cloudPush(true);
      return (ok === false && n() === 1) || JSON.stringify({ok, n: n()});
    }));

  /* ================= Einfuehrung fuer Neue (13.09.2026) =================
     Karl: das Tutorial *„muss jetzt passen"*, ein Freund empfiehlt die App gerade vielen.
     Brock zeigt die fuenf Reiter, einmal je Konto, nach dem Einrichtungs-Assistenten. */
  const tourBuehne = (lauf) => {
    const V = { profile, programs, active, view, session, schritt: tourSchritt, vorschau: tourVorschau };
    const pSicher = JSON.stringify(profile);
    try {
      session = V.session || { user:{id:'t'}, expires_at: Date.now()+3600e3, access_token:'x' };
      return lauf();
    } finally {
      tourSchritt = -1; tourVorschau = false; const el = document.getElementById('tour'); if (el) el.remove();
      profile = JSON.parse(pSicher); programs = V.programs; active = V.active; view = V.view;
      session = V.session; bindPlans(); render();
    }
  };
  const tourDa = () => !!document.getElementById('tour');
  const tourKlick = (act) => { const k = document.querySelector('#tour [data-act="' + act + '"]');
                               if (k) k.click(); return !!k; };

  /* 🔴 Der Einbau zuerst: jeder Schritt mit Ziel muss auf einen Knopf zeigen, den es in der
     Leiste WIRKLICH gibt. Wird ein Reiter umbenannt (`data-nav`), faende die Einfuehrung
     ihn still nicht mehr -- Brock redete dann ins Leere, ohne Ring, und nichts wuerde rot. */
  t('Jeder Schritt der Einfuehrung zeigt auf einen echten Knopf', () => {
    const fehlt = TOUR.filter(x => x.ziel && !document.querySelector('#nav button[data-nav="' + x.ziel + '"]'));
    return fehlt.length === 0 || 'kein Knopf fuer: ' + fehlt.map(x => x.ziel).join(', ');
  });
  t('Die Einfuehrung zeigt alle fuenf Reiter', () => {
    const reiter = Array.from(document.querySelectorAll('#nav button[data-nav]')).map(b => b.dataset.nav);
    const gezeigt = TOUR.map(x => x.ziel).filter(Boolean);
    const fehlt = reiter.filter(r => gezeigt.indexOf(r) < 0);
    return fehlt.length === 0 || 'nicht gezeigt: ' + fehlt.join(', ');
  });
  // Der Name im Satz kommt aus der Leiste -- nicht abgeschrieben.
  t('Brock nennt jeden Reiter mit dem Namen aus der Leiste', () => tourBuehne(() => {
    const falsch = [];
    TOUR.forEach((x, i) => { if (!x.ziel) return;
      tourSchritt = i; tourZeichnen();
      const name = document.querySelector('#nav button[data-nav="' + x.ziel + '"] .navtxt').textContent.trim();
      const blase = document.querySelector('#tour .bubble');
      if (!blase || blase.textContent.indexOf(name) < 0) falsch.push(x.ziel + ' ohne „' + name + '"'); });
    return falsch.length === 0 || falsch.join('; ');
  }));
  t('Der Ring sitzt auf dem gezeigten Knopf', () => tourBuehne(() => {
    /* ⚠️ Erst angemeldet zeichnen: ohne Sitzung traegt <body> die Klasse `gate`, die Leiste
       ist ausgeblendet und jeder Knopf meldet 0x0. Genau so ist diese Pruefung beim ersten
       Lauf gescheitert -- im echten Ablauf startet die Einfuehrung erst NACH `render()`. */
    view = 'home'; render();
    const i = TOUR.findIndex(x => x.ziel === 'erfolge');
    tourSchritt = i; tourZeichnen();
    const ring = document.querySelector('#tour .tour-ring');
    if (!ring) return 'kein Ring (Knopf ohne Flaeche?)';
    if (ring.dataset.ziel !== 'erfolge') return 'Ring zeigt auf ' + ring.dataset.ziel;
    const k = document.querySelector('#nav button[data-nav="erfolge"]').getBoundingClientRect();
    const r = ring.getBoundingClientRect();
    const drin = r.left <= k.left && r.top <= k.top && r.right >= k.right && r.bottom >= k.bottom;
    return drin || 'der Ring umschliesst den Knopf nicht';
  }));

  // ---- Wer sie bekommt ----
  t('Nach dem Assistenten kommt die Einfuehrung, einmal', () => tourBuehne(() => {
    delete profile.tour; profile.onboarded = false;
    startOnboard(); obDraft.name = 'Test'; obStep = OB_LAST; renderOnboard();
    const fertig = app.querySelector('[data-act="ob:finish"]');
    if (!fertig) return 'kein Fertig-Knopf im Assistenten';
    fertig.click();
    if (!tourDa()) return 'keine Einfuehrung nach „Bau ihn fuer mich"';
    return profile.tour === 'offen' || 'tour steht auf ' + profile.tour;
  }));
  /* ⚠️ Wer den Assistenten spaeter noch einmal durchlaeuft (neuer Plan), hat die
     Einfuehrung laengst gesehen. Sie darf dann nicht wiederkommen. */
  t('Den Assistenten nochmal durchlaufen bringt keine Einfuehrung', () => tourBuehne(() => {
    profile.tour = true; profile.onboarded = true;
    startOnboard(); obDraft.name = 'Test'; obStep = OB_LAST; renderOnboard();
    app.querySelector('[data-act="ob:finish"]').click();
    return !tourDa() || 'die Einfuehrung kam wieder';
  }));
  // Bestandskonten: eingerichtet, aber das Feld gibt es noch nicht.
  t('Bestandskonten gelten als gesehen', () => tourBuehne(() => {
    delete profile.tour; profile.onboarded = true; normalizeProfile();
    if (profile.tour !== true) return 'Bestandskonto: tour = ' + profile.tour;
    delete profile.tour; profile.onboarded = false; normalizeProfile();
    return profile.tour === undefined || 'neues Konto: tour = ' + profile.tour;
  }));

  // ---- Durchklicken ----
  t('Weiter bis zum Ende merkt sich die Einfuehrung', () => tourBuehne(() => {
    profile.tour = 'offen'; tourStarten(false);
    for (let i = 0; i < TOUR.length; i++) if (!tourKlick('tour:weiter')) return 'Weiter fehlt bei Schritt ' + (i+1);
    if (tourDa()) return 'die Einfuehrung steht noch';
    return profile.tour === true || 'tour = ' + profile.tour;
  }));
  t('Ueberspringen merkt sich die Einfuehrung auch', () => tourBuehne(() => {
    profile.tour = 'offen'; tourStarten(false);
    tourKlick('tour:weiter');
    if (!tourKlick('tour:ueber')) return 'kein Ueberspringen';
    return (!tourDa() && profile.tour === true) || 'da: ' + tourDa() + ', tour = ' + profile.tour;
  }));
  t('Der letzte Schritt hat kein Ueberspringen mehr', () => tourBuehne(() => {
    tourStarten(true); tourSchritt = TOUR.length - 1; tourZeichnen();
    return !document.querySelector('#tour [data-act="tour:ueber"]') || 'Ueberspringen am Ende';
  }));
  /* ⚠️ Karl muss sie ansehen koennen, um die Saetze zu korrigieren -- ohne dass sein
     eigenes Konto sich danach „gesehen" merkt oder etwas verliert. */
  t('Aus der Admin-Konsole abgespielt merkt sich nichts', () => tourBuehne(() => {
    profile.tour = 'offen'; tourStarten(true);
    for (let i = 0; i < TOUR.length; i++) tourKlick('tour:weiter');
    return profile.tour === 'offen' || 'tour = ' + profile.tour;
  }));
  t('Die Admin-Konsole bietet die Einfuehrung an', () => {
    const q = window.APP_QUELLE || ''; if (!q) return 'APP_QUELLE fehlt';
    if (q.indexOf('data-admin="tut:einfuehrung"') < 0) return 'kein Knopf';
    return /arg===['"]einfuehrung['"]\)\{\s*tourStarten\(true\)/.test(q) || 'der Knopf startet sie nicht als Vorschau';
  });
  // Wer die App mitten in der Einfuehrung zumacht, bekommt sie beim naechsten Start weiter.
  t('Eine offene Einfuehrung kommt beim Start wieder', () => {
    const q = window.APP_QUELLE || ''; if (!q) return 'APP_QUELLE fehlt';
    return /if\(session && profile\.tour === 'offen'[^\n]*tourStarten\(false\)/.test(q) || 'kein Fortsetzen beim Start';
  });

  /* ================= Besitzer-Kennung (13.09.2026) =================
     Karls Kollege: *„ein Training ist bei ihm verschwunden."* Das Anmelden schrieb den
     Cloud-Stand ueber das Geraet, statt zusammenzufuehren. Jeder Fall unten wird ECHT
     durchgespielt: Frage-Fenster, Klick, Schieben -- nur `fetch` ist ausgetauscht.
     ⚠️ Die Buehne sichert Zustand UND Speicher und stellt beides im finally zurueck.
     Ohne das hinge jede Pruefung von der Reihenfolge ab, in der sie laeuft. */
  const bKey = 'gymlog:besitzer';
  const bEinheit = (id, tage) => ({ id, date: Date.now() - (tage||1)*864e5, planName:'Probe',
                                    entries:[], xp:0, pr:0, dur:0 });
  const besitzerBuehne = async (aufbau, lauf) => {
    const V = { session, programs, sessions, profile, settings, active, dirty,
                fetch: window.fetch, schieben: bestenlisteSchieben };
    const speicher = {};
    ['besitzer','session','programs','sessions','profile','settings','active']
      .forEach(k => speicher[k] = localStorage.getItem('gymlog:' + k));
    const geschoben = [];
    try {
      bestenlisteSchieben = async () => true;
      window.fetch = async (url, opt) => {
        if (String(url).indexOf('/rest/v1/gymlog_data') >= 0 && opt && opt.method === 'POST')
          geschoben.push(JSON.parse(opt.body)[0].data);
        return { ok: true, status: 200, json: async () => [] };
      };
      session = { user:{id:'ich'}, expires_at: Date.now()+3600e3, access_token:'x', refresh_token:'r' };
      sessions = []; dirty = false;
      aufbau();
      return await lauf(geschoben);
    } finally {
      const m = document.getElementById('modal'); if (m) m.classList.remove('show');
      keyDialogAbbrechen = null;
      window.fetch = V.fetch; bestenlisteSchieben = V.schieben;
      session = V.session; programs = V.programs; sessions = V.sessions; profile = V.profile;
      settings = V.settings; active = V.active; dirty = V.dirty; bindPlans();
      Object.keys(speicher).forEach(k => speicher[k] === null
        ? localStorage.removeItem('gymlog:' + k) : localStorage.setItem('gymlog:' + k, speicher[k]));
    }
  };
  // Wartet, bis das Frage-Fenster steht (oder eben nicht), und liefert den Knopf.
  const fremdKnopf = async (id) => {
    for (let i = 0; i < 20; i++) { const k = document.getElementById(id);
      if (k && document.getElementById('modal').classList.contains('show')) return k;
      await new Promise(f => setTimeout(f, 0)); }
    return null;
  };
  const cloudMit = (...ids) => ({ programs:[], sessions: ids.map(id => bEinheit(id, 5)),
                                  profile:{xp:0, weights:[]}, settings:{rest:90} });

  // ---- 1. Der Fall des Kollegen: unbekannter Besitzer, eine Einheit nur hier ----
  await tA('Unbekannter Besitzer: es wird gefragt, und Ja uebernimmt die Einheit', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('nur-hier')]; },
    async (geschoben) => {
      const lauf = anmeldungAbgleichen({ ok:true, data: cloudMit('in-cloud') });
      const ja = await fremdKnopf('fremdJa');
      if (!ja) return 'es kam keine Frage';
      ja.click();
      if (await lauf !== 'fertig') return 'Ergebnis nicht fertig';
      const ids = sessions.map(x => x.id).sort().join(',');
      if (ids !== 'in-cloud,nur-hier') return 'auf dem Geraet: ' + ids;
      if (besitzerLesen() !== 'ich') return 'Besitzer ist ' + besitzerLesen();
      const oben = geschoben.length ? geschoben[geschoben.length-1].sessions.map(x => x.id).sort().join(',') : '';
      return oben === 'in-cloud,nur-hier' || 'hochgeschoben wurde: ' + (oben || 'nichts');
    }));
  await tA('Unbekannter Besitzer: Nein laesst die Cloud gelten', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('nur-hier')]; },
    async () => {
      const lauf = anmeldungAbgleichen({ ok:true, data: cloudMit('in-cloud') });
      const nein = await fremdKnopf('fremdNein');
      if (!nein) return 'es kam keine Frage';
      nein.click(); await lauf;
      const ids = sessions.map(x => x.id).join(',');
      return (ids === 'in-cloud' && besitzerLesen() === 'ich') || 'Geraet: ' + ids + ', Besitzer ' + besitzerLesen();
    }));
  /* ⚠️ Die Frage selbst muss sagen, WORUM es geht -- „3 Trainings" erkennt man als die
     eigenen oder nicht; „Daten" erkennt niemand. */
  await tA('Die Frage nennt die Zahl der Trainings', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('a'), bEinheit('b', 2)]; },
    async () => {
      const lauf = anmeldungAbgleichen({ ok:true, data: cloudMit('c') });
      const ja = await fremdKnopf('fremdJa'); if (!ja) return 'es kam keine Frage';
      const txt = document.getElementById('modal').textContent;
      ja.click(); await lauf;
      return txt.indexOf('2 Trainings') > -1 || 'im Fenster steht: ' + txt.slice(0, 120);
    }));

  // ---- 2. Gleiches Konto: nicht fragen, zusammenfuehren ----
  await tA('Gleiches Konto: keine Frage, beides bleibt', async () =>
    besitzerBuehne(() => { besitzerSetzen('ich'); sessions = [bEinheit('nur-hier')]; },
    async () => {
      const lauf = anmeldungAbgleichen({ ok:true, data: cloudMit('in-cloud') });
      if (await fremdKnopf('fremdJa')) { document.getElementById('fremdJa').click(); await lauf; return 'es wurde gefragt'; }
      await lauf;
      const ids = sessions.map(x => x.id).sort().join(',');
      return ids === 'in-cloud,nur-hier' || 'auf dem Geraet: ' + ids;
    }));

  // ---- 2a. Der Reset gewinnt (14.09.2026, Karls Entscheidung "b") ----
  // 🔴 Karls Fall: Reset am Handy, der PC hat noch alles. Vorher behielt der PC alles und
  // schob es zurueck. Jetzt: der PC uebernimmt den leeren Stand und schiebt DEN hoch.
  await tA('Reset am anderen Geraet: der PC uebernimmt den leeren Stand', async () =>
    besitzerBuehne(() => { besitzerSetzen('ich'); sessions = [bEinheit('alt-am-pc')];
                           profile = Object.assign({}, profile, {xp: 900}); dirty = true; },
    async (geschoben) => {
      const cloud = { programs:[], sessions:[], settings:{rest:90},
                      profile:{xp:0, weights:[], resetStand: Date.now()} };
      await anmeldungAbgleichen({ ok:true, data: cloud });
      if (sessions.length) return 'auf dem PC steht noch: ' + sessions.map(x => x.id).join(',');
      if (profile.xp !== 0) return 'XP auf dem PC: ' + profile.xp;
      const oben = geschoben[geschoben.length-1];
      return (oben && oben.sessions.length === 0) || 'hochgeschoben: ' + JSON.stringify(oben && oben.sessions);
    }));
  // Die Gegenrichtung: ein Geraet mit alter Fassung hat den alten Stand zurueckgeschoben.
  // Das zurueckgesetzte Geraet ist dabei NICHT dirty -- es muss trotzdem schieben.
  await tA('Juengerer Reset hier, alter Stand in der Cloud: hier gilt, und es wird geschoben', async () =>
    besitzerBuehne(() => { besitzerSetzen('ich'); sessions = [];
                           profile = Object.assign({}, profile, {xp: 0, resetStand: Date.now()}); dirty = false; },
    async (geschoben) => {
      await anmeldungAbgleichen({ ok:true, data: cloudMit('alt-1', 'alt-2') });
      if (sessions.length) return 'zurueckgekommen: ' + sessions.map(x => x.id).join(',');
      const oben = geschoben[geschoben.length-1];
      return (oben && oben.sessions.length === 0) || 'nicht geschoben: ' + JSON.stringify(geschoben.length);
    }));
  // 🔴 Die gefaehrliche Stelle: fremder Stand beim Anmelden. Ein Reset-Stempel von einem
  // fremden Geraet darf das Konto NICHT leerraeumen -- "Ja" heisst zusammenfuehren.
  await tA('Fremder Stand mit Reset-Stempel: Uebernehmen raeumt das Konto nicht leer', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('nur-hier')];
                           profile = Object.assign({}, profile, {resetStand: Date.now()}); },
    async () => {
      const lauf = anmeldungAbgleichen({ ok:true, data: cloudMit('im-konto') });
      const ja = await fremdKnopf('fremdJa');
      if (!ja) return 'es kam keine Frage';
      ja.click(); await lauf;
      const ids = sessions.map(x => x.id).sort().join(',');
      return ids === 'im-konto,nur-hier' || 'auf dem Geraet: ' + ids;
    }));

  // ---- 3. Anderes bekanntes Konto: nicht fragen, Cloud gilt ----
  await tA('Anderes Konto: keine Frage, die Cloud gilt', async () =>
    besitzerBuehne(() => { besitzerSetzen('vorgaenger'); sessions = [bEinheit('vom-vorgaenger')]; },
    async (geschoben) => {
      const lauf = anmeldungAbgleichen({ ok:true, data: cloudMit('meins') });
      if (await fremdKnopf('fremdJa')) { document.getElementById('fremdNein').click(); await lauf; return 'es wurde gefragt'; }
      await lauf;
      const ids = sessions.map(x => x.id).join(',');
      if (ids !== 'meins') return 'auf dem Geraet: ' + ids;
      const fremdOben = geschoben.some(b => (b.sessions||[]).some(x => x.id === 'vom-vorgaenger'));
      return !fremdOben || 'die Einheit des Vorgaengers wurde hochgeschoben';
    }));

  // ---- 4. Ein frisches Geraet fragt nie ----
  /* 🔴 Sonst kaeme die Frage bei JEDEM gewoehnlichen ersten Anmelden -- auf einem Geraet,
     auf dem nichts liegt als der Startplan. Eine Frage, die immer kommt, klickt man weg. */
  await tA('Ein frisches Geraet zaehlt nichts Fremdes', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); geraetLeeren(); },
    async () => {
      const leer = fremderStand({profile:{}}).gesamt, voll = fremderStand(cloudMit('x')).gesamt;
      return (leer === 0 && voll === 0) || 'gezaehlt: leeres Konto ' + leer + ', volles Konto ' + voll;
    }));

  // ---- 5. Kein Netz: nichts entscheiden, nichts schieben ----
  await tA('Ohne Netz bleibt alles, wie es ist', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('nur-hier')]; },
    async () => {
      const r = await anmeldungAbgleichen({ ok:false, data:null });
      if (r !== 'offen') return 'Ergebnis ' + r;
      if (besitzerLesen() !== undefined) return 'Besitzer wurde gesetzt: ' + besitzerLesen();
      return sessions.map(x => x.id).join(',') === 'nur-hier' || 'das Geraet hat sich veraendert';
    }));
  /* 🔴 Die zweite Luecke, gefunden beim Bauen: `cloudPush` ersetzt die GANZE Zeile. Nach
     einem Anmelden ohne Netz haette der erste Tipp einen ungeklaerten Stand ueber das
     Konto geschrieben. */
  await tA('Ein ungeklaerter Stand wird nicht hochgeschoben', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('nur-hier')]; },
    async (geschoben) => {
      const r = await cloudPush();
      return (r === false && geschoben.length === 0) || 'geschoben: ' + geschoben.length;
    }));
  await tA('Der eigene Stand wird weiter hochgeschoben', async () =>
    besitzerBuehne(() => { besitzerSetzen('ich'); sessions = [bEinheit('meins')]; },
    async (geschoben) => {
      const r = await cloudPush();
      return (r === true && geschoben.length === 1) || 'Ergebnis ' + r + ', geschoben ' + geschoben.length;
    }));

  // ---- 6. Das Fenster wird von aussen ueberschrieben ----
  /* ⚠️ Keine Antwort ist keine Antwort. Weder Ja noch Nein darf daraus werden -- beide
     veraendern etwas. Die Sitzung wird zurueckgenommen, das Geraet bleibt wie es war. */
  await tA('Ein fremdes Fenster bricht die Frage ab, ohne etwas zu aendern', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('nur-hier')]; },
    async (geschoben) => {
      const lauf = anmeldungAbgleichen({ ok:true, data: cloudMit('in-cloud') });
      if (!await fremdKnopf('fremdJa')) return 'es kam keine Frage';
      showModal('etwas anderes');
      const r = await lauf;
      if (r !== 'abgebrochen') return 'Ergebnis ' + r;
      if (session !== null) return 'die Sitzung steht noch';
      if (geschoben.length) return 'es wurde geschoben';
      return sessions.map(x => x.id).join(',') === 'nur-hier' || 'das Geraet hat sich veraendert';
    }));

  // ---- 7. Registrieren: das neue Konto bekommt keinen fremden Stand ungefragt ----
  await tA('Registrieren mit fremdem Stand: Nein faengt frisch an', async () =>
    besitzerBuehne(() => { localStorage.removeItem(bKey); sessions = [bEinheit('vom-vorgaenger')]; },
    async (geschoben) => {
      const lauf = anmeldungAbgleichen({ ok:true, data:null });
      const nein = await fremdKnopf('fremdNein'); if (!nein) return 'es kam keine Frage';
      nein.click(); await lauf;
      if (sessions.length) return 'auf dem Geraet stehen noch ' + sessions.length + ' Einheiten';
      if (besitzerLesen() !== 'ich') return 'Besitzer ist ' + besitzerLesen();
      const fremdOben = geschoben.some(b => (b.sessions||[]).length);
      return (geschoben.length > 0 && !fremdOben) || 'geschoben: ' + geschoben.length + ', fremd oben: ' + fremdOben;
    }));

  // ---- 8. Abmelden und Leeren: danach gehoert der Stand niemandem ----
  await tA('Nach dem Leeren gehoert der Stand niemandem', async () =>
    besitzerBuehne(() => { besitzerSetzen('ich'); },
    async () => { geraetLeeren(); return besitzerLesen() === null || 'Besitzer ist ' + besitzerLesen(); }));

  // ---- 9. Der Einbau: jeder Weg zu einer neuen Sitzung geht durch die Entscheidung ----
  /* 🔴 Die Lehre vom 31.08./01.09.: eine Reparatur an EINER von zwei Aufrufstellen. Genau
     das ist hier schon einmal passiert -- „Zusammenfuehren statt Ueberschreiben" kam nur in
     `cloudSyncStart` an, nie in `authSignIn`. Deshalb wird jede Aufrufstelle einzeln geprueft. */
  t('Anmelden geht durch die Besitzer-Entscheidung', () => {
    const q = authSignIn.toString();
    if (q.indexOf('anmeldungAbgleichen') < 0) return 'authSignIn ruft sie nicht';
    return !/loadBlob\(\s*res\.data\s*\)/.test(q) || 'authSignIn ueberschreibt noch direkt';
  });
  t('Registrieren geht durch die Besitzer-Entscheidung', () => {
    const q = authSignUp.toString();
    if (q.indexOf('anmeldungAbgleichen') < 0) return 'authSignUp ruft sie nicht';
    return !/setDirty\(true\);\s*await cloudPush\(\)/.test(q) || 'authSignUp schiebt noch ungefragt';
  });
  t('Der Start fragt nach, wenn die Kennung nicht passt', () =>
    /besitzerLesen\(\)\s*!==\s*session\.user\.id/.test(cloudSyncStart.toString())
    || 'cloudSyncStart prueft den Besitzer nicht');
  t('Schieben fragt zuerst nach dem Besitzer', () =>
    /^async function cloudPush\([^)]*\)\{\s*if\(!darfSchieben\(\)\)/.test(cloudPush.toString())
    || 'cloudPush prueft den Besitzer nicht als Erstes');
  /* ⚠️ Die Rueckfuellung darf NUR beim Laden stehen. In `cloudSyncStart` wuerde sie nach
     einem Passwort-Link einen unbekannten Stand still dem Konto zuschlagen. */
  t('Die Rueckfuellung steht beim Laden und nirgends sonst', () => {
    const q = window.APP_QUELLE || ''; if (!q) return 'APP_QUELLE fehlt';
    const treffer = q.split("besitzerLesen() === undefined").length - 1;
    if (treffer !== 1) return 'die Rueckfuellung steht ' + treffer + '-mal da';
    return cloudSyncStart.toString().indexOf('=== undefined') < 0 || 'sie steht in cloudSyncStart';
  });
  t('Die Bestenliste schiebt nur den eigenen Stand', () =>
    /^async function bestenlisteSchieben\(\)\{[\s\S]{0,400}?if\(!darfSchieben\(\)/.test(bestenlisteSchieben.toString())
    || 'bestenlisteSchieben prueft den Besitzer nicht');
  t('Abmelden leert ueber geraetLeeren', () =>
    /geraetLeeren\(\)/.test(authSignOut.toString()) || 'authSignOut leert selbst und setzt keinen Besitzer');

  /* 🟡 Das Abmelden raeumte die Liste, liess aber die 30-Sekunden-Bremse stehen --
     "Erfolge" hing nach dem naechsten Anmelden bis zu einer halben Minute im Platzhalter,
     und das sah exakt aus wie Laden. */
  t('Abmelden loest auch die 30-Sekunden-Bremse', () => {
    const sV = session, zV = bestenlisteZuletzt, bV = bestenliste;
    try {
      bestenlisteZuletzt = Date.now();
      clearSession();
      return bestenlisteZuletzt === 0 || 'die Bremse steht noch auf ' + bestenlisteZuletzt;
    } finally {
      session = sV; DB.set('session', sV); bestenlisteZuletzt = zV; bestenliste = bV;
    }
  });


  /* 🟡 Dieselbe Kollision wie mit der Pausenuhr, eine Ebene weiter: bei laufender Uhr
     wich das Band nach oben aus -- genau in den Toast hinein (11 px, und der Toast deckt
     mit z-index 60 die Oberkante zu). ⚠️ Der Toast wird hier absichtlich lang gemacht:
     kurz passt er, zweizeilig nicht. */
  t('Das Offline-Band liegt auch nicht auf dem Toast', () => {
    const b = document.getElementById('offlineband');
    const to = document.getElementById('toast');
    if (!b || !to) return 'Band oder Toast gibt es nicht';
    const warBand = b.classList.contains('show'), warKlasse = document.body.className;
    const warUhr = tb.classList.contains('show'), warInhalt = tb.innerHTML;
    const warToast = to.classList.contains('show'), warText = to.textContent;
    try {
      document.body.classList.remove('gate', 'setup');
      tb.innerHTML = '<div class="timer"><div class="time">1:15</div>'
        + '<div class="bar"><i style="width:80%"></i></div>'
        + '<button class="t-btn">OK</button></div>';
      tb.classList.add('show');
      to.textContent = 'Eine laengere Meldung, die auf schmalen Schirmen zwei Zeilen braucht';
      to.classList.add('show');
      b.classList.add('show');
      const rb = b.getBoundingClientRect(), rt = to.getBoundingClientRect();
      if (rb.height === 0 || rt.height === 0) return 'eines von beiden wird nicht gezeichnet';
      const ueber = !(rb.bottom <= rt.top || rb.top >= rt.bottom);
      return !ueber || ('sie ueberlappen: Band ' + Math.round(rb.top) + '-' + Math.round(rb.bottom)
                        + ', Toast ' + Math.round(rt.top) + '-' + Math.round(rt.bottom));
    } finally {
      tb.innerHTML = warInhalt; to.textContent = warText;
      if (!warUhr) tb.classList.remove('show');
      if (!warToast) to.classList.remove('show');
      if (!warBand) b.classList.remove('show');
      document.body.className = warKlasse;
    }
  });

  t('Ohne Netz steht der Hinweis da', () => {
    return mitNetz(false, () => {
      offlineBandSetzen();
      const b = document.getElementById('offlineband');
      if (!b) return 'das Band gibt es gar nicht';
      return b.classList.contains('show') || 'das Band bleibt versteckt';
    });
  });
  t('Mit Netz ist der Hinweis weg', () => {
    return mitNetz(true, () => {
      offlineBandSetzen();
      const b = document.getElementById('offlineband');
      return (b && !b.classList.contains('show')) || 'das Band steht trotz Netz da';
    });
  });
  /* ⚠️ Der Text darf NICHT behaupten, etwas sei nicht gespeichert. `navigator.onLine` sagt
     nur "dieses Geraet hat eine Verbindung", und gespeichert ist ohnehin immer -- die Daten
     liegen im Geraet. Ein falscher Alarm hier waere schlimmer als gar keiner. */
  t('Der Offline-Hinweis behauptet keinen Datenverlust', () => {
    const b = document.getElementById('offlineband');
    if (!b) return 'das Band gibt es gar nicht';
    const txt = b.textContent;
    if (/nicht gespeichert|verloren|Fehler/i.test(txt)) return 'der Text macht Angst: ' + txt;
    return /Ger.t/.test(txt) || 'der Text sagt nicht, wo die Aenderungen bleiben';
  });
  // ⚠️ Und der Einbau: ohne die zwei Lauscher merkt das Band den Wechsel nie.
  t('Das Band haengt an online UND offline', () => {
    const q = document.documentElement.innerHTML;
    return (/addEventListener\('online',\s*offlineBandSetzen\)/.test(q)
         && /addEventListener\('offline',\s*offlineBandSetzen\)/.test(q))
      || 'mindestens ein Lauscher fehlt';
  });


  /* 🔴 Nachgemessen am 06.09.2026: das Offline-Band lag genau auf der Pausenuhr
     (Band 372-406, Uhr 355-428) -- ausgerechnet waehrend des Trainings, wo die Uhr das
     Wichtigste auf dem Schirm ist. Diese Pruefung misst echte Rechtecke, keine CSS-Zeilen:
     eine Regel kann richtig aussehen und trotzdem nicht greifen. */
  t('Das Offline-Band liegt nicht auf der Pausenuhr', () => {
    const b = document.getElementById('offlineband');
    if (!b) return 'das Band gibt es gar nicht';
    const warBand = b.classList.contains('show'), warKlasse = document.body.className;
    const warUhr = tb.classList.contains('show'), warInhalt = tb.innerHTML;
    try {
      document.body.classList.remove('gate', 'setup');
      tb.innerHTML = '<div class="timer"><div class="time">1:15</div>'
        + '<div class="bar"><i style="width:80%"></i></div>'
        + '<button class="t-btn">-15</button><button class="t-btn">OK</button></div>';
      tb.classList.add('show');
      b.classList.add('show');
      const rb = b.getBoundingClientRect(), rt = tb.getBoundingClientRect();
      if (rb.height === 0 || rt.height === 0) return 'eines von beiden wird gar nicht gezeichnet';
      const ueber = !(rb.bottom <= rt.top || rb.top >= rt.bottom);
      return !ueber || ('sie ueberlappen: Band ' + Math.round(rb.top) + '-' + Math.round(rb.bottom)
                        + ', Uhr ' + Math.round(rt.top) + '-' + Math.round(rt.bottom));
    } finally {
      tb.innerHTML = warInhalt;
      if (!warUhr) tb.classList.remove('show');
      if (!warBand) b.classList.remove('show');
      document.body.className = warKlasse;
    }
  });

  /* 🟡 `[data-go]` stand im Druckzustand und traf NICHTS -- diese App kennt kein einziges
     `data-go`. Ein toter Selektor kostet nichts und faellt nie auf. Genau deshalb hier. */
  /* 🟡 Der Druckzustand hatte anfangs `[data-go]` mit drin -- und diese App kennt kein
     einziges `data-go`. Ein toter Selektor kostet nichts, tut nichts und faellt nie auf.

     ⚠️ Die erste Fassung dieser Pruefung suchte im Quelltext nach dem Namen und fand
     dabei den KOMMENTAR, der die Entfernung erklaert -- rot, obwohl alles richtig war.
     Deshalb liest sie jetzt die echten CSS-Regeln aus `document.styleSheets`: dort stehen
     keine Kommentare, nur das, was der Browser tatsaechlich anwendet.

     Die Regel: jeder Attribut-Selektor in einer :active-Regel muss im Quelltext auch als
     echtes Attribut vorkommen (`data-nav=`), nicht nur als Selektor. */
  t('Der Druckzustand hat keine toten Selektoren', () => {
    const q = window.APP_QUELLE;
    const namen = new Set();
    /* \U0001f534 Diese Schleife hatte am 06.09.2026 selbst die Bauform, die wir suchen: ein
       `catch`, das jeden Fehler schluckte. Ein Wurf beim ERSTEN Blatt sah danach genauso
       aus wie "es gibt keine Attribut-Selektoren" -- und die Pruefung meldete das
       Harmlosere. Jetzt wird der Wurf festgehalten und im Ergebnis genannt. */
    const fehler = [];
    /* [!] Hier stand zuerst `if (r.cssRules) { sammle(...); continue; }` -- und damit wurde
       JEDE Regel uebersprungen. Seit Chrome die CSS-Verschachtelung kann, hat auch eine
       ganz normale Style-Regel ein `cssRules`: eine LEERE Liste, aber ein Objekt, und ein
       Objekt ist wahr. Die Pruefung meldete daraufhin "keine Attribut-Selektoren
       gefunden" -- also das Harmlose, obwohl sie in Wahrheit nichts angesehen hatte.
       Deshalb jetzt: erst den Selektor lesen, dann nur bei ECHTEM Inhalt absteigen. */
    const sammle = (regeln) => {
      for (const r of Array.from(regeln)) {
        const sel = r.selectorText || '';
        if (sel.indexOf(':active') >= 0) {
          const treffer = sel.match(/\[[a-zA-Z-]+\]/g) || [];
          treffer.forEach(x => namen.add(x.slice(1, -1)));
        }
        if (r.cssRules && r.cssRules.length) sammle(r.cssRules);
      }
    };
    for (const bl of Array.from(document.styleSheets)) {
      try { sammle(bl.cssRules); } catch (err) { fehler.push(err.name + ': ' + err.message); }
    }
    if (namen.size === 0)
      return fehler.length ? ('die Regeln waren nicht lesbar - ' + fehler[0])
                           : 'gar keine Attribut-Selektoren im Druckzustand gefunden';
    // Jeder Selektor muss im Quelltext auch als echtes Attribut vorkommen, nicht nur als Regel.
    const tot = [...namen].filter(n => q.indexOf(n + '=') < 0);
    return tot.length === 0 || 'trifft nichts: ' + tot.join(', ');
  });
  // ♿ Wer "Bewegung reduzieren" gesetzt hat, darf kein zuckendes Bild bekommen.
  t('Der Druckzustand achtet auf "Bewegung reduzieren"', () => {
    const q = document.documentElement.innerHTML;
    const i = q.indexOf('.btn:active');
    if (i < 0) return 'kein Druckzustand gefunden';
    /* ⚠️ Bewusst grosszuegig: zwischen der Regel und ihrer Ruecknahme stehen Kommentare,
       und die wachsen. Ein zu enges Fenster macht die Pruefung rot, ohne dass sich am
       Verhalten etwas geaendert hat -- genau einmal passiert, am 06.09.2026 abends. */
    const rest = q.slice(i, i + 2400);
    if (!/prefers-reduced-motion/.test(rest)) return 'keine Ruecknahme fuer reduzierte Bewegung';
    return /transform:\s*none/.test(rest) || 'die Ruecknahme laesst das Zusammenziehen stehen';
  });

  // ⚠️ Der wichtigere Fall: eine Erinnerung, die nach dem Erledigen stehen bleibt, ist keine.
  // 🔴 Ohne Schalter waere die Erinnerung eine Aufforderung, die man nicht loswird.
  t('Ausgeschaltet steht die Wiege-Erinnerung nicht mehr da', () => {
    const wV = profile.weights, eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.weights = [];
    profile.erinnerungen = {wiegen:false, essen:false, ts:Date.now()};
    view = 'home'; render();
    const h = app.innerHTML;
    profile.weights = wV; profile.erinnerungen = eV; session = sV;
    return !h.includes('Heute wiegen') || 'Erinnerung steht trotz Aus';
  });
  // Karls Ansage vom 29.08.: der erklaerende Satz stand jeden Tag da und sagte jeden Tag
  // dasselbe. ⚠️ Auf der Kalorien-Seite bleibt er -- dort steht er einmal, nicht taeglich.
  t('Kein erklaerender Satz mehr in der Wiege-Erinnerung', () => {
    const wV = profile.weights, eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.weights = [{date: Date.now() - 3*864e5, kg: 79}];
    profile.erinnerungen = {wiegen:true, essen:false, ts:Date.now()};
    view = 'home'; render();
    const h = app.innerHTML;
    profile.weights = wV; profile.erinnerungen = eV; session = sV;
    if (!h.includes('Heute wiegen')) return 'Erinnerung fehlt ganz';
    if (h.includes('Am besten morgens vor dem Essen')) return 'Der Satz steht noch da';
    if (h.includes('Zuletzt')) return 'Das Zuletzt-Gewicht steht noch da';
    return true;
  });

  t('Nach einer Mahlzeit ist die Essens-Erinnerung weg', () => {
    const mV = kcalInit().meals, eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    kcalInit().meals = [{id:'m1', date: Date.now(), name:'Brot', kcal:200, p:8, menge:'1 Scheibe'}];
    profile.erinnerungen = {wiegen:false, essen:true, ts:Date.now()};
    view = 'home'; render();
    const h = app.innerHTML;
    kcalInit().meals = mV; profile.erinnerungen = eV; session = sV;
    return !h.includes('Essen eintragen') || 'Erinnerung steht trotz Mahlzeit von heute';
  });
  t('Ausgeschaltet steht die Essens-Erinnerung nicht mehr da', () => {
    const mV = kcalInit().meals, eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    kcalInit().meals = [];
    profile.erinnerungen = {wiegen:false, essen:false, ts:Date.now()};
    view = 'home'; render();
    const h = app.innerHTML;
    kcalInit().meals = mV; profile.erinnerungen = eV; session = sV;
    return !h.includes('Essen eintragen') || 'Erinnerung steht trotz Aus';
  });

  // ---- Der Kippschalter (Karls Ansage 29.08.2026) ----
  // Vorher stand dort ein Knopf mit "Ausschalten"/"Einschalten" -- der sagt, was PASSIEREN
  // WUERDE, nicht was IST.
  // ✅ 11.09.2026: aus zwei Schaltern sind DREI geworden -- "Schritte gestern" ist
  // dazugekommen (Karls Ansage: "genau wie die anderen 2 Widgets ... entfernen koennen").
  t('Beide Erinnerungen haben einen echten Schalter, keinen Knopf mit Text', () => {
    const eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.erinnerungen = {wiegen:true, schritte:false, ts:Date.now()};
    view = 'settings'; render();
    const alle = [...document.querySelectorAll('[data-act^="erinn:"]')];
    const h = app.innerHTML;
    profile.erinnerungen = eV; session = sV;
    if (alle.length !== 2) return 'erwartet 2 Schalter, gefunden ' + alle.length;
    const keinSchalter = alle.filter(b => b.getAttribute('role') !== 'switch');
    if (keinSchalter.length) return keinSchalter.length + ' ohne role="switch"';
    // aria-checked muss den ZUSTAND spiegeln, nicht die Absicht des Klicks.
    const anZustand = alle.map(b => b.getAttribute('aria-checked')).join(',');
    if (anZustand !== 'true,false') return 'aria-checked: ' + anZustand;
    if (h.includes('Ausschalten') || h.includes('Einschalten')) return 'der alte Text-Knopf ist zurueck';
    return true;
  });
  // 🔴 Die eigentliche Pruefung: der Knopf muss sichtbar woanders sitzen. Ein Schalter,
  // der in beiden Stellungen gleich aussieht, ist kein Schalter -- und genau das passiert,
  // wenn die Klasse `an` gesetzt wird, das CSS sie aber nicht kennt (oder umgekehrt).
  // ⚠️ Hier IST das messbar, anders als beim Punkt in der Kurve: es sind HTML-Elemente,
  // getBoundingClientRect liefert dort die volle Kaestchen-Groesse.
  t('Der Knopf des Schalters sitzt an und aus wirklich woanders', () => {
    const eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.erinnerungen = {wiegen:true, schritte:false, ts:Date.now()};
    view = 'settings'; render();
    const anS  = document.querySelector('[data-act="erinn:wiegen:aus"]');   // steht auf AN
    const ausS = document.querySelector('[data-act="erinn:schritte:an"]');     // steht auf AUS
    if (!anS || !ausS) { profile.erinnerungen = eV; session = sV; return 'Schalter nicht gefunden'; }
    const versatz = el => {
      const knopf = el.querySelector('i');
      if (!knopf) return null;
      const a = el.getBoundingClientRect(), b = knopf.getBoundingClientRect();
      return (a.width > 0 && b.width > 0) ? (b.left - a.left) : null;
    };
    const vAn = versatz(anS), vAus = versatz(ausS);
    profile.erinnerungen = eV; session = sV;
    if (vAn === null || vAus === null) return 'Knopf nicht gezeichnet';
    // 18 px sind der gebaute Weg; mit 12 als Schwelle faellt jede stille Entkopplung auf,
    // ohne dass eine kleine Masskorrektur die Pruefung rot macht.
    return (vAn - vAus > 12)
      || 'Versatz nur ' + (vAn - vAus).toFixed(1) + ' px (an bei ' + vAn.toFixed(1) + ', aus bei ' + vAus.toFixed(1) + ')';
  });

  // 🔴 Und der Einbau, nicht nur das Teil: der Schalter in den Einstellungen muss die
  // Karte auf der Startseite auch wirklich verschwinden lassen. Geprueft mit echtem Klick.
  t('Der Schalter in den Einstellungen schaltet die Karte wirklich ab', () => {
    const wV = profile.weights, eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.weights = [];
    profile.erinnerungen = {wiegen:true, essen:true, ts:0};
    view = 'settings'; render();
    const knopf = document.querySelector('[data-act="erinn:wiegen:aus"]');
    if (!knopf) { profile.weights = wV; profile.erinnerungen = eV; session = sV; return 'kein Schalter in den Einstellungen'; }
    knopf.click();
    const nachAus = erinnerungAn('wiegen');
    view = 'home'; render();
    const h = app.innerHTML;
    profile.weights = wV; profile.erinnerungen = eV; session = sV; view = 'home'; render();
    if (nachAus !== false) return 'Schalter hat nichts umgestellt';
    return !h.includes('Heute wiegen') || 'Karte steht trotz ausgeschaltetem Schalter';
  });

  t('Nach dem Wiegen ist die Erinnerung weg', () => {
    const vorher = profile.weights, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.weights = [{date: Date.now(), kg: 78.5}];
    view = 'home'; render();
    const h = app.innerHTML;
    profile.weights = vorher; session = sV;
    return !h.includes('Heute wiegen') || 'Erinnerung steht trotz Eintrag von heute';
  });
  // 🔴 Und der Einbau, nicht nur das Teil: der Knopf auf der Startseite muss denselben
  // Weg gehen wie der auf der Kalorien-Seite. Geprueft wird mit einem echten Klick.
  t('Eintragen von der Startseite aus traegt wirklich ein', () => {
    const vorher = profile.weights, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    profile.weights = [];
    view = 'home'; render();
    const feld = document.getElementById('wInput');
    const knopf = document.querySelector('[data-act="addweight"]');
    if (!feld || !knopf) { profile.weights = vorher; session = sV; return 'Feld oder Knopf fehlt'; }
    feld.value = '77.3';
    knopf.click();
    const neu = profile.weights.slice();
    const nochDa = app.innerHTML.includes('Heute wiegen');
    profile.weights = vorher; session = sV; view = 'home'; render();
    if (neu.length !== 1) return 'erwartet 1 Eintrag, es sind ' + neu.length;
    if (neu[0].kg !== 77.3) return 'Wert nicht uebernommen: ' + neu[0].kg;
    return !nochDa || 'Erinnerung stand nach dem Eintragen noch da';
  });

  // ---- Beschriftung der Kurve (Karls Meldung 28.08.2026) ----
  // ⚠️ Die vier Pruefungen darunter fassen bewusst das ERGEBNIS von lineChart an und nicht
  // eine Hilfsfunktion. Am 27.08. sind an einem Abend dreimal Gegenproben gruen geblieben,
  // weil sie den Baustein direkt aufriefen und seinen Einbau nie sahen.
  t('Kurve beschriftet die Seite mit hoechstem, mittlerem und tiefstem Wert', () => {
    const html = lineChart([70,80,90], 300, 110, {einheit:'kg'});
    const y = (html.match(/class="chart-y[^"]*">(.*?)<\/div>/)||[])[1] || '';
    const txt = y.replace(/<[^>]+>/g,'|').split('|').filter(Boolean);
    return (txt.length === 3 && txt[0] === '90 kg' && txt[1] === '80' && txt[2] === '70')
      || JSON.stringify(txt);
  });
  t('Kurve beschriftet unten mit erstem und letztem Datum', () => {
    const t1 = new Date(2026,7,1).getTime(), t2 = new Date(2026,7,20).getTime();
    const html = lineChart([70,80], 300, 110, {x:[t1,t2]});
    const x = (html.match(/class="chart-x">(.*?)<\/div>/)||[])[1] || '';
    const txt = x.replace(/<[^>]+>/g,'|').split('|').filter(Boolean);
    return (txt.length === 2 && txt[0] === '01.08.' && txt[1] === '20.08.') || JSON.stringify(txt);
  });
  /* ⚠️ DIESE REGEL IST AM 02.09.2026 ABGELOEST WORDEN, und der Grund gehoert
     festgehalten, weil er zeigt, warum sie vorher richtig war.
     Bis dahin sassen die Punkte gleichmaessig nebeneinander. Ein Datum in der Mitte der
     Flaeche war deshalb nur bei ungerader Punktzahl ehrlich -- bei vier Punkten haette
     es bei 50 % gestanden, waehrend sein Punkt bei 33 % sass. Eine stille Luege.
     ✅ Mit der Zeitachse ist die Mitte der Flaeche immer ein echter Zeitpunkt: die
     Mitte zwischen erstem und letztem Eintrag. Sie gehoert keinem Punkt mehr, und genau
     deshalb stimmt sie -- unabhaengig von der Punktzahl.
     🔴 Die alte Pruefung ist also nicht geloescht, weil sie stoerte, sondern weil
     ihre Voraussetzung weggefallen ist. Was sie geschuetzt hat, prueft die naechste. */
  t('Bei gerader Punktzahl nennt die Mitte den Zeitpunkt, nicht den Punkt', () => {
    // Sechs Tage, 01.08. bis 06.08. -- die zeitliche Mitte ist der 03.08. um 12 Uhr,
    // also der 03.08. Kein einziger Messpunkt liegt dort, und das ist der Punkt.
    const ts = [0,1,2,3,4,5].map(i => new Date(2026,7,1+i).getTime());
    const html = lineChart([1,2,3,4,5,6], 300, 110, {x:ts});
    const x = (html.match(/class="chart-x">(.*?)<\/div>/)||[])[1] || '';
    const txt = x.replace(/<[^>]+>/g,'|').split('|').filter(Boolean);
    return (txt.length === 3 && txt[0] === '01.08.' && txt[1] === '03.08.' && txt[2] === '06.08.')
      || JSON.stringify(txt);
  });

  /* ================================ Die Zeitachse selbst (02.09.2026)
     🔴 Bis heute war der Abstand der Punkte die REIHENFOLGE, nicht die Zeit. Bei
     „1 Jahr" sah eine Pause von drei Monaten aus wie ein einzelner Tag -- die Kurve
     behauptete einen Verlauf, den es nicht gab. Betraf alle drei Kurven, seit es sie gibt.
     ⚠️ Gemessen wird an der gezeichneten Linie, nicht an einer Hilfsfunktion:
     dieselbe Vorsicht wie bei den vier Pruefungen darueber. */
  /* ⚠️ Die LINIE, nicht die Flaeche. Im SVG steht die Flaeche zuerst, und sie
     traegt zwei zusaetzliche Punkte, mit denen sie unten wieder zumacht. Beim ersten
     Anlauf hat dieser Helfer genau die gegriffen und fuenf Punkte gemeldet, wo drei
     sind -- die Pruefung war rot aus dem falschen Grund. */
  const punkteX = (html) => {
    const d = (html.match(/<path d="([^"]*)" fill="none"/)||[])[1] || '';
    return d.split(/[ML]/).filter(Boolean).map(s => parseFloat(s.trim().split(' ')[0]));
  };
  t('Eine lange Pause macht ein breites Stueck Kurve', () => {
    // Drei Punkte: 01.08., 02.08., dann ein halbes Jahr Pause bis 01.02.2027.
    const ts = [new Date(2026,7,1).getTime(), new Date(2026,7,2).getTime(),
                new Date(2027,1,1).getTime()];
    const xs = punkteX(lineChart([80,81,82], 300, 110, {x:ts}));
    if(xs.length !== 3) return 'die Linie hat ' + xs.length + ' Punkte';
    const kurz = xs[1]-xs[0], lang = xs[2]-xs[1];
    return lang > kurz * 20 || ('ein Tag ist ' + kurz.toFixed(1) + ' breit, ein halbes Jahr '
      + lang.toFixed(1) + ' -- der Abstand haengt weiter an der Reihenfolge');
  });
  t('Gleiche Abstaende bleiben gleich breit', () => {
    const ts = [0,1,2,3].map(i => new Date(2026,7,1+i).getTime());
    const xs = punkteX(lineChart([80,81,82,83], 300, 110, {x:ts}));
    if(xs.length !== 4) return 'die Linie hat ' + xs.length + ' Punkte';
    const a = xs[1]-xs[0], b = xs[2]-xs[1], c = xs[3]-xs[2];
    return (Math.abs(a-b) < 0.2 && Math.abs(b-c) < 0.2)
      || ('Abstaende: ' + [a,b,c].map(v=>v.toFixed(1)).join(', '));
  });
  /* ⚠️ Ohne Zeitstempel gibt es nichts zu verteilen -- dann MUSS der alte,
     gleichmaessige Abstand gelten. Sonst waere die Uebungs-Kurve kaputt, sobald jemand
     lineChart ohne opt.x aufruft. */
  t('Ohne Zeitstempel bleibt es beim gleichmaessigen Abstand', () => {
    const xs = punkteX(lineChart([80,81,90,91], 300, 110, {}));
    if(xs.length !== 4) return 'die Linie hat ' + xs.length + ' Punkte';
    const a = xs[1]-xs[0], b = xs[2]-xs[1], c = xs[3]-xs[2];
    return (Math.abs(a-b) < 0.2 && Math.abs(b-c) < 0.2)
      || ('Abstaende: ' + [a,b,c].map(v=>v.toFixed(1)).join(', '));
  });
  /* 🔴 Und der Fall, an dem eine Zeitachse still kaputtgeht: `exHistory` folgt der
     Reihenfolge in `sessions`, und dass die nach Datum sortiert ist, ist nirgends
     zugesichert. Bei einem Ruecksprung wuerde die Linie zickzack laufen. Dann lieber der
     alte Massstab -- ein falscher Abstand ist besser als eine Linie, die zurueckspringt. */
  t('Springen die Zeitstempel zurueck, gilt wieder die Reihenfolge', () => {
    const ts = [new Date(2026,7,10).getTime(), new Date(2026,7,1).getTime(),
                new Date(2026,7,20).getTime()];
    const xs = punkteX(lineChart([80,81,82], 300, 110, {x:ts}));
    if(xs.length !== 3) return 'die Linie hat ' + xs.length + ' Punkte';
    return (xs[0] < xs[1] && xs[1] < xs[2])
      || ('die Linie laeuft zurueck: ' + xs.map(v=>v.toFixed(1)).join(', '));
  });
  t('Fallen alle Eintraege auf denselben Zeitpunkt, bricht nichts', () => {
    const z = new Date(2026,7,1).getTime();
    const xs = punkteX(lineChart([80,81,82], 300, 110, {x:[z,z,z]}));
    return (xs.length === 3 && xs.every(v => isFinite(v)) && xs[0] < xs[2])
      || ('Punkte: ' + JSON.stringify(xs));
  });
  t('Ungerade Punktzahl ab fuenf bekommt ein mittleres Datum', () => {
    const ts = [0,1,2,3,4].map(i => new Date(2026,7,1+i).getTime());
    const html = lineChart([1,2,3,4,5], 300, 110, {x:ts});
    const x = (html.match(/class="chart-x">(.*?)<\/div>/)||[])[1] || '';
    const txt = x.replace(/<[^>]+>/g,'|').split('|').filter(Boolean);
    return (txt.length === 3 && txt[1] === '03.08.') || JSON.stringify(txt);
  });
  t('Ohne Zeitstempel steht unten gar nichts statt leerer Kaesten', () => {
    return !lineChart([70,80], 300, 110).includes('chart-x') || 'leere Achse gebaut';
  });
  // ⚠️ Sonst stuenden bei lauter gleichen Werten drei gleiche Zahlen untereinander und
  // taeuschten eine Spanne vor, die es nicht gibt.
  t('Lauter gleiche Werte ergeben nur EINE Zahl an der Seite', () => {
    const html = lineChart([80,80,80], 300, 110, {einheit:'kg'});
    const y = (html.match(/class="chart-y[^"]*">(.*?)<\/div>/)||[])[1] || '';
    return (y.split('<span>').length - 1 === 1 && html.includes('chart-y einer'))
      || 'y: ' + y;
  });
  t('Volumen wird als ganze Zahl beschriftet, nicht mit Komma', () => {
    const html = lineChart([1000,4820], 300, 110, {einheit:'kg', fmt:v=>Math.round(v).toLocaleString('de-DE')});
    return html.includes('4.820 kg') || 'keine 4.820 kg: ' + html.slice(0,200);
  });

  // ---- Und der Einbau: rufen die drei Kurven in der App die Beschriftung auch auf? ----
  // ⚠️ Genau hier war am 27.08. dreimal die Luecke. Eine beschriftete Kurve nuetzt nichts,
  // wenn renderExDetail() sie ohne Zeitstempel aufruft.
  t('Alle drei Kurven der App bekommen Zeitstempel mit', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    // ⚠️ Kein /lineChart\([^)]*\)/ -- die Aufrufe enthalten selbst Klammern (map(...)),
    // die Suche braeche mitten im Aufruf ab und faende dann ueberall „kein x:".
    const rufe = q.split('lineChart(').slice(1)
      .map(s => s.slice(0, 160))
      .filter(s => !s.startsWith('vals,w,h,opt'));
    /* ⚠️ Wieder drei (03.09.2026 abends): die Gewichtskurve war an diesem Abend kurz
       geloescht und ist zurueck -- im Koerper-Tab, wo gewogen wird. Dazu die zwei
       Kurven der Uebungs-Historie.
       ➡️ **Vier seit dem 12.09.2026**: die Schritte-Kurve ist dazugekommen (Karls Ansage).
       🔴 **Diese Zaehlung liest den Quelltext als TEXT.** Wer in einem Kommentar
       `lineChart` MIT Klammer schreibt, wird hier als Aufruf mitgezaehlt -- die Pruefung
       geht rot, ohne dass ein Aufruf dazugekommen waere. Beim Bauen der Schritte-Kurve
       ist genau das passiert. Kein stiller Fehler, aber einer, dessen Meldung in die
       falsche Richtung zeigt -- deshalb steht der Hinweis jetzt in der Meldung selbst. */
    /* ➡️ **Fuenf seit dem 16.09.2026**: die XP-Kurve ist dazugekommen (Karls Ansage
       „eine Kurve für xp Wachstum unter xp"). */
    if (rufe.length !== 5) return 'erwartet 5 Aufrufe, gefunden ' + rufe.length
      + ' (Achtung: `lineChart` mit Klammer in einem KOMMENTAR zaehlt hier mit)';
    const ohne = rufe.filter(s => s.indexOf('{x:') < 0);
    return ohne.length === 0 || 'ohne Datum: ' + ohne.join(' // ');
  });

  /* ---- Was am 10.09.2026 abends dazukam (Karls Liste vom Handy) ---- */

  /* 🔴 Der Fund, der achtzehn Tage still dastand: neben der Flammen-Serie stand ein
     unsichtbares Steuerzeichen (U+0082) und dahinter eine glatte 2.
     ⚠️ Diese Pruefung sucht die GANZE Datei ab, nicht nur diese eine Stelle: entstanden
     ist der Fehler beim Schreiben durch ein Skript, und der naechste entstuende woanders. */
  t('Nirgends ein unsichtbares Steuerzeichen im Quelltext', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const treffer = [];
    for (let i = 0; i < q.length; i++) {
      const c = q.charCodeAt(i);
      // C0 ohne Tab/Zeilenumbruch, dazu C1 (U+0080..U+009F) -- alles unsichtbar.
      const boese = (c < 32 && c !== 9 && c !== 10 && c !== 13) || (c >= 128 && c <= 159);
      if (boese) treffer.push('U+' + c.toString(16) + ' bei ' + i + ': ' + JSON.stringify(q.slice(Math.max(0,i-25), i+15)));
      if (treffer.length > 2) break;
    }
    return treffer.length === 0 || treffer.join(' // ');
  });




  /* 🔴 Karls Ansage: „Wiegen darf nur 1mal am Tag zu den Erfolgen gezählt werden."
     Die Gegenprobe ist der Kern: zwei Eintraege am SELBEN Tag muessen eins ergeben.
     Genau der Fall kommt ueber den Abgleich zweier Geraete zustande -- `addWeight()`
     verhindert ihn nur auf dem eigenen. */
  t('Zweimal am selben Tag gewogen zaehlt einmal', () => {
    const wVorher = profile.weights;
    profile.weights = [{date:new Date(2026,7,5,7,0).getTime(), kg:80},
                       {date:new Date(2026,7,5,21,0).getTime(), kg:79.8},
                       {date:new Date(2026,7,6,7,0).getTime(), kg:79.5}];
    const tage = wiegeTage();
    profile.weights = wVorher;
    return tage === 2 || 'gezaehlt: ' + tage + ' statt 2';
  });

  t('Der Wiege-Erfolg haengt an den Tagen, nicht an den Zeilen', () => {
    const wVorher = profile.weights;
    const tag = new Date(2026,7,5,7,0).getTime();
    profile.weights = [0,1,2,3,4].map(i => ({date: tag + i*1000, kg: 80 - i/10}));
    const e = ERFOLGE.find(x => x.id === 'k2');
    const ist = e.ist();
    profile.weights = wVorher;
    return ist === 1 || 'k2 zaehlt ' + ist + ' statt 1';
  });

  /* ---- Der Zeitraum der Gewichtskurve ist am 03.09.2026 entfallen ----
     Hier standen elf Pruefungen: vier fuer `weightImFenster()` (1 Woche / 1 Monat /
     1 Jahr / Max), dazu die Knoepfe, das Schneiden der Kurve und die leeren Zeitraeume.
     🔴 Sie sind mit der Sache verschwunden, nicht mit ihrer Anzeige -- `GW_FENSTER`,
     `gwFenster` und `weightImFenster()` gibt es nicht mehr. Pruefungen fuer geloeschten
     Code laufen entweder rot oder, schlimmer, gruen gegen eine Attrappe.
     ⚠️ Die eine Pruefung darunter, die den Zeitraum NICHT braucht, bleibt: die drei
     Kaesten im Koerper-Tab zeigen weiter Start / Aktuell / seit Start. */
  const gwTage = n => Date.now() - n*864e5;

  /* 🔴 Die drei Kaesten oben zeigen weiter die ganze Geschichte, die Kurve darunter
     nur den Zeitraum. „kg seit Start" haelt die beiden auseinander — ohne das Wort
     liest man bei „1 Woche" die Differenz eines halben Jahres als die der Woche. */
  /* ⚠️ Diese Beschriftung steht seit dem 02.09.2026 NICHT mehr neben der Kurve
     (die ist im Verlauf), sondern in den drei stillen Kaesten im Koerper-Tab selbst --
     genau dort, wo gewogen wird. Deshalb view='body', nicht koerperHtml(). */
  t('Die Differenz sagt dazu, dass sie ab Start zaehlt', () => {
    const wV=profile.weights, sV=session;
    session={user:{id:'test'}, expires_at:Date.now()+3600e3, access_token:'x'};
    profile.weights=[{date:gwTage(200),kg:84},{date:gwTage(2),kg:79}];
    view='koerper'; render();
    const h=app.innerHTML;
    profile.weights=wV; session=sV; view='home'; render();
    if(!h.includes('kg seit Start')) return 'die Differenz sagt nicht, worauf sie sich bezieht';
    return !h.includes('kg Differenz') || 'die alte, mehrdeutige Beschriftung steht noch da';
  });
  /* Die Spanne „78-79 kg" neben der Ueberschrift „Verlauf" ist am 03.09.2026 mit der
     Kurve entfallen -- sie beschrieb den gewaehlten Zeitraum, und den gibt es nicht mehr.
     Die Ueberschrift „Gewicht" traegt jetzt die Zahl der Eintraege, das prueft die
     Verlauf-Pruefung weiter oben mit. */

  // ---- Verlauf je Uebung ----
  t('Verlauf nimmt nur abgehakte Saetze', () => {
    sessions = [{date:Date.now(), entries:[{name:'A', sets:[
      {done:true, weight:60, reps:10},{done:false, weight:99, reps:10}]}]}];
    const h = exHistory('A');
    return (h.length === 1 && h[0].w === 60 && h[0].sets === 1) || JSON.stringify(h);
  });
  t('Einheit ohne abgehakte Saetze taucht nicht auf', () => {
    sessions = [{date:Date.now(), entries:[{name:'A', sets:[{done:false, weight:60, reps:10}]}]}];
    return eq(exHistory('A').length, 0);
  });
  t('Verlauf einer unbekannten Uebung ist leer', () => eq(exHistory('Gibtsnicht').length, 0));
  t('Verlauf nimmt das schwerste Gewicht der Einheit', () => {
    sessions = [{date:Date.now(), entries:[{name:'A', sets:[
      {done:true, weight:60, reps:10},{done:true, weight:70, reps:8}]}]}];
    return eq(exHistory('A')[0].w, 70);
  });
  /* 🔴 30.08.2026: der Aufwaermsatz zaehlte hier mit, ueberall sonst nicht. Ein
     eingetippter Zahlendreher im Aufwaermfeld hob damit „Bestes kg" an, ohne je ein
     Rekord zu sein -- deshalb steht er hier absichtlich SCHWERER als der Arbeitssatz.
     Die drei Zahlen zusammen: sonst geht eine der drei still wieder kaputt. */
  t('Verlauf laesst den Aufwaermsatz aussen vor', () => {
    sessions = [{date:Date.now(), entries:[{name:'A', sets:[
      {done:true, weight:100, reps:5, warm:true},
      {done:true, weight:60,  reps:10}]}]}];
    const h = exHistory('A')[0];
    return (h.sets === 1 && h.w === 60 && h.vol === 600 && h.reps === 10)
      || 'Aufwaermsatz zaehlt mit: ' + JSON.stringify(h);
  });
  t('Verlauf und Einheiten-Liste zaehlen dieselben Saetze', () => {
    const en = [{name:'A', sets:[{done:true, weight:50, reps:8, warm:true},
                                 {done:true, weight:80, reps:8},
                                 {done:true, weight:80, reps:8}]}];
    sessions = [{date:Date.now(), entries:en}];
    // doneSets() steht unter der Einheit im Verlauf, exHistory().sets in der Uebung darunter.
    return eq(exHistory('A')[0].sets, doneSets(en));
  });
  t('Verlauf und Einheiten-Liste zaehlen dasselbe Volumen', () => {
    const en = [{name:'A', sets:[{done:true, weight:50, reps:8, warm:true},
                                 {done:true, weight:80, reps:8}]}];
    sessions = [{date:Date.now(), entries:en}];
    return eq(exHistory('A')[0].vol, volume(en));
  });

  // ---- Jahresraster ----
  /* 🔴 30.08.2026: das Raster kannte nur Volumen. Klimmzuege, Liegestuetze, Dips, Plank,
     Crunches -- alle in der Bibliothek, alle mit Gewicht 0, also `volume()` = 0, also
     dieselbe Farbe wie ein Ruhetag. Das Raster beantwortet genau EINE Frage
     („bin ich drangeblieben?") und gab sie fuer Koerpergewichts-Training falsch. */
  const rasterProbe = (sess) => { const v = sessions; sessions = sess;
    const h = jahresRaster(); sessions = v; return h; };
  const zelleHeute = (h) => {
    const d = new Date(); d.setHours(0,0,0,0);
    const i = h.indexOf('title="' + d.toLocaleDateString('de-DE'));
    return i < 0 ? '' : h.slice(i, h.indexOf('></div>', i));
  };
  t('Ein Koerpergewichts-Tag zaehlt als trainiert', () => {
    const h = rasterProbe([{date:Date.now(), entries:[{name:'Klimmzuege',
      sets:[{done:true, weight:0, reps:8},{done:true, weight:0, reps:8}]}]}]);
    return h.indexOf('1 Tag trainiert') > -1 || 'zaehlt nicht: ' + h.slice(0, 200);
  });
  t('Ein Koerpergewichts-Tag ist im Raster eingefaerbt', () => {
    const h = rasterProbe([{date:Date.now(), entries:[{name:'Klimmzuege',
      sets:[{done:true, weight:0, reps:8}]}]}]);
    const z = zelleHeute(h);
    if (!z) return 'die Zelle von heute war nicht zu finden';
    // Stufe 0 ist --card2 und heisst ab jetzt ausschliesslich "hier war nichts".
    return z.indexOf('--ok') > -1 || 'sieht aus wie ein Ruhetag: ' + z;
  });
  t('Ein Tag ohne Einheit bleibt die Ruhetag-Farbe', () => {
    const h = rasterProbe([{date: Date.now() - 3*864e5, entries:[{name:'A',
      sets:[{done:true, weight:50, reps:10}]}]}]);
    const z = zelleHeute(h);
    if (!z) return 'die Zelle von heute war nicht zu finden';
    /* ⚠️ Nicht auf `--card2` pruefen: Stufe 1 ist ein color-mix AUS --ok UND --card2 und
       enthaelt beide Namen. Der Unterschied, der zaehlt, ist allein das Gruen. */
    return z.indexOf('--ok') < 0 || 'ein leerer Tag ist eingefaerbt: ' + z;
  });
  /* ⚠️ Die Zahl stand unter der Ueberschrift „Dein Jahr", zaehlte aber ALLE Tage seit
     jeher -- also auch Kaestchen, die gar nicht gezeichnet werden. Faellt erst auf, wenn
     die App aelter als 53 Wochen ist; dann aber dauerhaft. */
  t('Tage trainiert zaehlt nur, was auch gezeichnet ist', () => {
    const h = rasterProbe([
      {date: Date.now() - 400*864e5, entries:[{name:'A', sets:[{done:true, weight:50, reps:10}]}]},
      {date: Date.now(),             entries:[{name:'A', sets:[{done:true, weight:50, reps:10}]}]}]);
    return h.indexOf('1 Tag trainiert') > -1 || 'zaehlt ausserhalb des Rasters mit';
  });
  // ⚠️ „1 Saetze" — derselbe Fehler wie „Dreissig Wiegen" am 29.08. Beim Volumen gibt es
  // keine Mehrzahl, bei den Saetzen schon, und die Zahl 1 kommt genau am Anfang vor.
  t('Ein einzelner Satz heisst Satz, nicht Saetze', () => {
    const h = rasterProbe([{date:Date.now(), entries:[{name:'Plank',
      sets:[{done:true, weight:0, reps:1}]}]}]);
    const z = zelleHeute(h);
    return z.indexOf('1 Satz') > -1 && z.indexOf('1 Sätze') < 0 || 'steht da: ' + z;
  });
  t('Zwei Einheiten an einem Tag sind ein Tag', () => {
    const h = rasterProbe([
      {date: Date.now(), entries:[{name:'A', sets:[{done:true, weight:50, reps:10}]}]},
      {date: Date.now(), entries:[{name:'B', sets:[{done:true, weight:50, reps:10}]}]}]);
    return h.indexOf('1 Tag trainiert') > -1 || 'ein Tag doppelt gezaehlt';
  });

  // ---- Ausgeruesteter Rang ----
  t('Ohne Auswahl gilt der echte Rang', () => {
    profile.xp = 0; profile.rankSkin = null;
    return eq(equippedRank().name, rankForLevel(1).name);
  });
  t('Ein erreichter Rang laesst sich tragen', () => {
    profile.xp = xpForLevel(10); profile.rankSkin = 3;      // Noob (min 3)
    return eq(equippedRank().name, 'Noob');
  });
  // ⚠️ Wichtig: ein noch nicht erreichter Rang darf NICHT tragbar sein — sonst
  // liesse sich der Gigachad-Brock per Datensatz erschleichen.
  t('Ein nicht erreichter Rang faellt auf den echten zurueck', () => {
    profile.xp = 0; profile.rankSkin = 45;                  // Gigachad
    return eq(equippedRank().name, rankForLevel(1).name);
  });
  t('Ein unbekannter Rang faellt auf den echten zurueck', () => {
    profile.xp = xpForLevel(10); profile.rankSkin = 999;
    return eq(equippedRank().name, rankForLevel(10).name);
  });
  profile.rankSkin = null;

  // ---- Zielbereiche und Satzzahlen ----
  t('Wenig Volumen: Ziel 6-10 Wdh', () => { profile.vol='low';  return eq(repRange().join('-'), '6-10'); });
  t('Mittel (im Speicher high): Ziel 8-12 Wdh',  () => { profile.vol='high'; return eq(repRange().join('-'), '8-12'); });
  t('Viel Volumen: 4 Saetze 8-14 Wdh',  () => { profile.vol='viel'; return eq(volSets()+' '+repRange().join('-'), '4 8-14'); });
  t('Eigenes Volumen baut mit den eigenen Werten', () => {
    const v = profile.vol, e = profile.volEigen, d = profile.days;
    profile.vol = 'eigen'; profile.volEigen = {s:5, lo:4, hi:6, u:4}; profile.days = [0,2,4];
    const p = buildPlans()[0], x = p.exercises[0];
    profile.vol = v; profile.volEigen = e; profile.days = d;
    return eq([p.exercises.length, x.sets, exLabel(x)].join(' '), '4 5 4–6');
  });
  t('Uebung schlaegt die globale Wahl', () => {
    profile.vol = 'high';
    return eq(exRange({vol:'low'}).join('-'), '6-10');
  });
  t('Beschriftung passt zum Bereich', () => eq(exLabel({vol:'low'}), '6–10'));
  t('Wenig 2 Saetze, Mittel 3', () => { const v = profile.vol; profile.vol='low'; const a = volSets(); profile.vol='high';
    const b = volSets(); profile.vol = v; return eq(a+' '+b, '2 3'); });
  t('Ohne Angabe gilt die globale Wahl', () => { profile.vol='low'; return eq(volOf(null), 'low'); });
  t('Ohne alles gilt viel Volumen', () => {
    const v = profile.vol; delete profile.vol;
    const r = volOf(null); profile.vol = v;
    return eq(r, 'high');
  });

  // ---- Aufwaermen am Plan ----
  t('Plan mit warmup:true gewinnt', () => { profile.warmup=false; return eq(planWarm({warmup:true}), true); });
  t('Plan mit warmup:false gewinnt', () => { profile.warmup=true; return eq(planWarm({warmup:false}), false); });
  t('Ohne Angabe am Plan gilt das Profil', () => { profile.warmup=true; return eq(planWarm({}), true); });
  // ⚠️ Auch hier lag ich zuerst falsch: ich hatte `false` erwartet. Ohne Plan ist die
  // Profil-Einstellung aber die richtige Antwort auf „wird aufgewaermt?" — nicht „nein".
  t('Ohne Plan gilt ebenfalls das Profil', () => {
    profile.warmup = true;  const an  = planWarm(null);
    profile.warmup = false; const aus = planWarm(null);
    return (an === true && aus === false) || (an + '/' + aus);
  });



  /* ================== Die Funde des Fund-Suchers vom 04.09.2026 ==================
     Alle sieben liefen durch 834 gruene Pruefungen. Diese hier sind die Gegenproben --
     jede faellt, wenn man die zugehoerige Reparatur zuruecknimmt. */






  // ================================================================ Problem melden (23.08.2026)
  t('Eine Meldung landet zuerst im Geraet', () => {
    localStorage.removeItem(MELD_KEY);
    meldungAnlegen('Der Timer bleibt stehen');
    const l = meldungenLesen();
    return (l.length === 1 && l[0].text === 'Der Timer bleibt stehen') || JSON.stringify(l);
  });
  // ⚠️ Die Felder muessen GENAU die sein, die der Trigger in supabase-meldungen.sql
  // ausliest. Fehlt eines, steht in Discord ein "?" - und niemand merkt es, weil
  // die Meldung ja ankommt.
  t('Das Umfeld hat die Felder, die der Trigger liest', () => {
    const u = umfeldSammeln();
    const muss = ['fassung','netz','bildschirm','einheiten','letzterAbgleich','geraet'];
    const fehlt = muss.filter(k => u[k] === undefined);
    return fehlt.length === 0 || 'fehlt: ' + fehlt.join(', ');
  });
  // ➡️ 14.09.2026: Karls Erfolgs-Werte, jede Zahl einzeln -- eine vertauschte faellt sonst nicht auf.
  t('Erfolgs-Werte nach Karls Liste vom 14.09.', () => {
    const soll = {e1:50, e2:250, e3:800, e4:1600, v2:180, v3:600, v4:1000, v5:2000, k1:20, k4:1000};
    const falsch = Object.keys(soll).filter(id => { const e = ERFOLGE.find(x => x.id === id);
      return !e || e.xp !== soll[id]; });
    return falsch.length === 0 || 'falsch/fehlt: ' + falsch.join(', ');
  });
  t('Tausend Tonnen = 1.000.000 kg, ein Jahr wiegen = 365', () => {
    const v5 = ERFOLGE.find(x => x.id === 'v5'), k4 = ERFOLGE.find(x => x.id === 'k4');
    return !!(v5 && v5.ziel === 1000000 && k4 && k4.ziel === 365 && ERFOLG_SVG[v5.svg] && ERFOLG_SVG[k4.svg])
      || 'Ziel oder Symbol stimmt nicht';
  });
  t('Rekord-Erfolge und „Eine Tonne" sind raus', () => {
    const da = ERFOLGE.filter(e => ['r1','r2','r3','v1'].includes(e.id) || e.gr === 'Rekorde').map(e => e.id);
    return da.length === 0 || 'noch da: ' + da.join(', ');
  });
  t('Gigachad-Erfolg sitzt auf Level 50 wie der Rang', () => {
    const l3 = ERFOLGE.find(x => x.id === 'l3'), giga = RANKS[RANKS.length-1];
    return (l3 && l3.ziel === giga.min && giga.min === 50) || 'Erfolg ' + (l3 && l3.ziel) + ', Rang ' + giga.min;
  });
  t('Ein alter Rekord-Haken im Profil stoert die Erfolge-Ansicht nicht', () => {
    const merkE = profile.erfolge; profile.erfolge = {r1:true, r2:true, v1:true};
    try { renderErfolge(); return true; } catch(x) { return 'Absturz: ' + x.message; }
    finally { profile.erfolge = merkE; }
  });
  t('Die Fassung steht nicht auf leer', () =>
    (typeof APP_FASSUNG === 'string' && APP_FASSUNG.length > 0) || 'leer');
  // Karls Ansage vom 14.09.2026: Beta-Hinweis und Fassung auf den Ladeschirm.
  t('Der Ladeschirm zeigt Beta-Version und die echte Fassung', () => {
    const f = document.querySelector('#splash .fassung');
    if (!f) return 'kein .fassung im Ladeschirm';
    const txt = f.textContent;
    return (txt.includes('Beta') && txt.includes(APP_FASSUNG)) || 'steht dort: ' + txt;
  });
  t('Sehr langer Text wird gekuerzt', () => {
    localStorage.removeItem(MELD_KEY);
    meldungAnlegen('x'.repeat(9000));
    return eq(meldungenLesen()[0].text.length, 4000);
  });
  t('Zwei Meldungen bekommen verschiedene Kennungen', () => {
    localStorage.removeItem(MELD_KEY);
    meldungAnlegen('eins'); meldungAnlegen('zwei');
    const l = meldungenLesen();
    return (l[0].id !== l[1].id) || 'gleiche id: ' + l[0].id;
  });
  t('Ungelesene Antworten werden gezaehlt', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([
      {id:'a', antwort:'passt', gelesen_am:null},
      {id:'b', antwort:'auch', gelesen_am:'2026-08-23T10:00:00Z'},
      {id:'c', antwort:null, gelesen_am:null}]));
    return eq(postfachUngelesen(), 1);
  });
  t('Ohne Antwort keine rote Zahl', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:null, gelesen_am:null}]));
    return eq(postfachUngelesen(), 0);
  });
  // ---- Der Fehler vom 25.08.2026: Antwort kam an, Ansicht zeichnete sich nie neu ----
  // Verglichen wurde die ANZAHL der Zeilen. Eine Antwort legt keine Zeile an, sie fuellt
  // `antwort` in einer bestehenden -- die Anzahl blieb gleich, also passierte nichts.
  // Sichtbar wurde sie erst nach einem Neustart, weil dann der Spiegel gezeichnet wurde.
  t('Eine Antwort loest ein Neuzeichnen aus, obwohl die Anzahl gleich bleibt', () => {
    const vorher = [{id:'a', antwort:null, gelesen_am:null}];
    const nachher= [{id:'a', antwort:'Hi', gelesen_am:null}];
    if (vorher.length !== nachher.length) return 'Aufbau falsch: Anzahl unterscheidet sich';
    return postfachGeaendert(vorher, nachher)
      || 'kein Neuzeichnen - genau der Fehler vom 25.08.';
  });
  t('Ohne Aenderung wird NICHT neu gezeichnet', () => {
    const l = [{id:'a', antwort:'Hi', gelesen_am:null}];
    return !postfachGeaendert(l, l.map(m => ({...m}))) || 'zeichnet grundlos neu';
  });
  t('Gleicher Bestand ergibt gleiche Signatur', () => {
    const l = [{id:'a', antwort:'Hi', gelesen_am:null}, {id:'b', antwort:null, gelesen_am:null}];
    return eq(postfachSignatur(l), postfachSignatur(l.map(m => ({...m}))));
  });
  t('Gelesen-Markieren aendert die Signatur', () => {
    const vorher = [{id:'a', antwort:'Hi', gelesen_am:null}];
    const nachher= [{id:'a', antwort:'Hi', gelesen_am:'2026-08-25T05:00:00Z'}];
    return (postfachSignatur(vorher) !== postfachSignatur(nachher)) || 'unveraendert';
  });
  t('Ein leeres Postfach hat eine Signatur, keine Ausnahme', () =>
    eq(postfachSignatur([]), '') && eq(postfachSignatur(null), ''));
  // ⚠️ Der Meldetext gehoert NICHT in die Signatur: er liegt fest, sobald die Meldung
  // raus ist. Waere er drin, kaeme kein Fehler dabei heraus - nur eine Signatur, die
  // mehr beobachtet als sich aendern kann.
  t('Der Meldetext geht nicht in die Signatur ein', () => {
    const a = [{id:'a', text:'eins', antwort:'Hi', gelesen_am:null}];
    const b = [{id:'a', text:'zwei', antwort:'Hi', gelesen_am:null}];
    return eq(postfachSignatur(a), postfachSignatur(b));
  });

  // ---- Die rote Zahl an der unteren Leiste (25.08.2026, v30) ----
  t('Die untere Leiste bekommt die rote Zahl', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([
      {id:'a', antwort:'Hi', gelesen_am:null},
      {id:'b', antwort:'Auch', gelesen_am:null}]));
    setNav();
    const p = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    return (p && p.textContent === '2') || 'gefunden: ' + (p ? p.textContent : 'nichts');
  });
  t('Ohne ungelesene Antwort verschwindet sie wieder', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([
      {id:'a', antwort:'Hi', gelesen_am:'2026-08-25T05:00:00Z'}]));
    setNav();
    return !document.querySelector('#nav button[data-nav="profil"] .navpunkt') || 'steht noch da';
  });
  /* ⚠️ Sie sitzt da, wo der Weg ins Postfach anfaengt -- an 'Trainieren' waere sie eine
     Zahl, hinter der nichts steckt.
     ✅ 11.09.2026: das ist ab jetzt der PROFIL-Knopf. Bis heute war es das Zahnrad; das
     ist an diesem Tag aus der Leiste gefallen (Karls Ansage), und die Einstellungen samt
     Postfach sind seither vom Profil aus erreichbar.
     ⚠️ Seit dem 27.08.2026 gibt es an der Leiste ZWEI Zahlen: die rote und die goldene
     am Pokal. Die Pruefung fragt deshalb gezielt nach der roten -- vorher stand hier
     `#nav .navpunkt` und traf ploetzlich die goldene mit. */
  t('Sie sitzt am Profil, nicht woanders', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    setNav();
    const rote = [...document.querySelectorAll('#nav .navpunkt')].filter(p => !p.classList.contains('gold'));
    if (rote.length !== 1) return rote.length + ' rote Punkte statt einem';
    return rote[0].closest('button').dataset.nav === 'profil'
      || 'sitzt an: ' + rote[0].closest('button').dataset.nav;
  });
  t('Mehr als neun werden zu 9+', () => {
    localStorage.setItem(POST_KEY, JSON.stringify(
      Array.from({length:12}, (_,i) => ({id:'x'+i, antwort:'Hi', gelesen_am:null}))));
    setNav();
    return eq(document.querySelector('#nav button[data-nav="profil"] .navpunkt').textContent, '9+');
  });
  // 🔴 Die rote Zahl ist eine Anforderung ("da liegt etwas fuer dich"), die goldene eine
  // Belohnung. Saehen sie gleich aus, waere die Unterscheidung nur in meinem Kopf.
  t('Rote und goldene Zahl sind unterscheidbar', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    const merkG = profile.erfolgeGesehen, merkS = sessions;
    // Eine Einheit genuegt -- "Angefangen" (e1) ist damit erfuellt und noch nicht gesehen.
    // (Ohne Uebungen, `einheitMit` steht in dieser Datei erst weiter unten.)
    sessions = [{ id:'a1', date:Date.now(), entries:[], xp:0, pr:0 }];
    profile.erfolgeGesehen = {};
    setNav();
    const rot  = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    const gold = document.querySelector('#nav button[data-nav="erfolge"] .navpunkt');
    const ok = !!rot && !!gold && !rot.classList.contains('gold') && gold.classList.contains('gold');
    profile.erfolgeGesehen = merkG; sessions = merkS;
    return ok || 'rot=' + (rot && rot.className) + ' gold=' + (gold && gold.className);
  });
  // ⚠️ Karls Meldung: auf dem PC stand die Zahl in der Mitte der Seitenleiste statt am
  // Wort. Die Ursache war der Bezugsrahmen -- sie hing am Knopf, nicht an der Beschriftung.
  t('Die Zahl haengt an der Beschriftung, nicht am Knopf', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    setNav();
    const p = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    return (!!p && !!p.parentElement && p.parentElement.classList.contains('navtxt'))
      || 'haengt an: ' + (p ? p.parentElement.className || p.parentElement.tagName : 'nichts');
  });
  t('Jeder Leisten-Knopf hat eine Beschriftung im eigenen Span', () => {
    const knoepfe = [...document.querySelectorAll('#nav button')];
    const ohne = knoepfe.filter(b => !b.querySelector('.navtxt'));
    return ohne.length === 0 || 'ohne .navtxt: ' + ohne.map(b => b.dataset.nav).join(', ');
  });

  // ---- Der Sprung ins Postfach reisst kein Training auseinander ----
  // 🔴 Das ist der einzige Nachteil, den das Direktspringen hat: wer zwischen zwei Saetzen
  // aufs Handy schaut, waere mitten aus seiner Einheit gerissen worden.
  t('Waehrend eines Trainings wird NICHT ins Postfach gesprungen', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    const vorherActive = active, vorherView = view;
    active = { start: Date.now(), ex: [] };      // ein laufendes Training vortaeuschen
    view = 'home';
    const gesprungen = postfachSpringen();
    const wo = view;
    active = vorherActive; view = vorherView;
    if (gesprungen) return 'ist gesprungen, obwohl ein Training laeuft';
    return eq(wo, 'home');
  });
  // ⚠️ Und die rote Zahl muss trotzdem erscheinen -- sonst waere das Nicht-Springen ein
  // stilles Verschlucken der Antwort statt eines Aufschubs.
  t('Bei laufendem Training bleibt die rote Zahl stehen', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    const vorherActive = active, vorherView = view;
    active = { start: Date.now(), ex: [] }; view = 'home';
    postfachSpringen();
    const p = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    const txt = p ? p.textContent : null;
    active = vorherActive; view = vorherView;
    return eq(txt, '1');
  });
  t('Ohne laufendes Training wird gesprungen', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    const vorherActive = active, vorherView = view;
    active = null; view = 'home';
    const gesprungen = postfachSpringen();
    const wo = view;
    active = vorherActive; view = vorherView; render();
    return (gesprungen && wo === 'meldung') || 'gelandet auf: ' + wo;
  });
  // Der Weg von der Mitteilung ins offene Fenster: der Service Worker schickt eine
  // Nachricht, die App hoert darauf. Fehlt eines von beidem, passiert gar nichts.
  t('Der Service Worker schickt die Nachricht ins offene Fenster', () => {
    const sw = SW_QUELLE;
    return (/postMessage\(\s*\{\s*typ:\s*'postfach'/.test(sw)) || 'kein postMessage im notificationclick';
  });
  t('Bei geschlossener App wird mit #postfach geoeffnet', () => {
    return (/openWindow\(ziel \+ '#postfach'\)/.test(SW_QUELLE)) || 'oeffnet ohne #postfach';
  });

  // ================================================ XP-Umbau (26.08.2026, v31)
  // Hilfsbau: eine Einheit mit n Saetzen zu je (kg x wdh), die ersten `prs` als Rekord.
  const einheitMit = (n, kg, wdh, prs) => {
    const sets = Array.from({length:n}, () => ({weight:kg, reps:wdh, done:true}));
    if (prs) for (let i=0; i<prs && i<n; i++) sets[i].pr = true;
    return [{ name:'Test', sets }];
  };

  // ---- DIE Pruefung: der Grund, warum ueberhaupt umgebaut wurde ----
  // Vorher: Anfaenger-Oberkoerper 210 XP, Fortgeschritten-Beine 630 XP. Faktor 3,0.
  // Kniebeugen bewegen nun mal mehr Kilo als Curls - ein ehrlich harter Oberkoerpertag
  // war weniger wert als ein lockerer Beintag, und wer stark ist, stieg dreimal so schnell auf.
  t('Ein Beintag ist nicht mehr dreimal so viel wert wie ein Oberkoerpertag', () => {
    const ober = sessXP(einheitMit(12, 100, 2, 2), 2);   // 12 Saetze,  2.400 kg, 2 Rekorde
    const bein = sessXP(einheitMit(18, 200, 6, 2), 2);   // 18 Saetze, 21.600 kg, 2 Rekorde
    const faktor = bein / ober;
    if (faktor >= 2) return 'Faktor ' + faktor.toFixed(2) + ' - immer noch die alte Schieflage';
    return faktor > 1 || 'Faktor ' + faktor.toFixed(2) + ' - der Beintag muesste etwas mehr geben, nicht weniger';
  });
  // Der Deckel ist der eigentliche Eingriff, nicht der Rekord-Bonus. Ohne ihn waechst der
  // Volumenanteil mit der Kraft unbegrenzt weiter und frisst alles andere auf.
  t('Das Volumen ist bei 100 XP gedeckelt', () =>
    eq(volXP(einheitMit(20, 500, 20, 0)), VOL_XP_MAX));
  t('Wenig Volumen zaehlt weiter voll mit', () =>
    eq(volXP(einheitMit(10, 100, 2, 0)), 40));
  t('Karls Ansage: Gewicht wird weiter belohnt', () => {
    const leicht = sessXP(einheitMit(10, 10, 2, 0), 0);
    const schwer = sessXP(einheitMit(10, 100, 2, 0), 0);
    return schwer > leicht || 'schweres Training bringt nicht mehr als leichtes';
  });
  t('Jeder Rekord bringt 20 XP', () =>
    eq(sessXP(einheitMit(10, 100, 2, 3), 3) - sessXP(einheitMit(10, 100, 2, 0), 0), 60));
  // Ob ein Satz Rekord war, haengt an der Historie zum Zeitpunkt des Trainings. Wer das aus
  // den Saetzen herleiten wollte, bekaeme beim Nachrechnen eine andere Zahl als beim Beenden.
  t('Die Rekordzahl kommt von aussen, nicht aus den Saetzen', () => {
    const en = einheitMit(10, 100, 2, 0);
    return eq(sessXP(en, 4) - sessXP(en, 0), 80);
  });
  /* ➡️ 14.09.2026, Karls Regel: ein Rekord je Uebung und Tag, beim ersten Mal keiner.
     Vorher zaehlte jeder Satz -- die zwei Pruefungen dazu (zaehleRekorde) sind mit der
     Funktion weggefallen. Gerechnet wird ab Mittag heute, damit kein Lauf um Mitternacht
     zwei Tage vermischt. */
  const RK_JETZT = tagesBeginn(Date.now()) + 12*3600000, RK_TAG = 864e5;
  const rkAlt = (tage, name, kg) => ({ id:'rk'+Math.random(), date: RK_JETZT - tage*RK_TAG, xp:0, pr:0,
    entries:[{ name, sets:[{done:true, weight:kg, reps:5}] }] });
  const rkEn = (name, ...kgs) => [{ name, sets: kgs.map(kg => ({done:true, weight:kg, reps:5})) }];
  const rkMit = (liste, fn) => { const m = sessions; sessions = liste; try { return fn(); } finally { sessions = m; } };
  t('Rekord: das erste Mal gibt keinen', () =>
    rkMit([], () => eq(rekordeDerEinheit(rkEn('Bank', 60, 60, 60), RK_JETZT), 0)));
  t('Rekord: drei Saetze ueber dem alten Bestwert sind EIN Rekord', () =>
    rkMit([rkAlt(3,'Bank',80)], () => eq(rekordeDerEinheit(rkEn('Bank', 85, 85, 90), RK_JETZT), 1)));
  t('Rekord: gleiches Gewicht ist keiner', () =>
    rkMit([rkAlt(3,'Bank',80)], () => eq(rekordeDerEinheit(rkEn('Bank', 80, 80), RK_JETZT), 0)));
  t('Rekord: zwei Uebungen geschlagen = zwei', () =>
    rkMit([rkAlt(3,'Bank',80), rkAlt(2,'Knie',100)],
      () => eq(rekordeDerEinheit(rkEn('Bank', 85).concat(rkEn('Knie', 105)), RK_JETZT), 2)));
  t('Rekord: dieselbe Uebung zweimal im Plan zaehlt einmal', () =>
    rkMit([rkAlt(3,'Bank',80)], () => eq(rekordeDerEinheit(rkEn('Bank', 85).concat(rkEn('Bank', 90)), RK_JETZT), 1)));
  t('Rekord: zweite Einheit am selben Tag bringt keinen zweiten', () =>
    rkMit([rkAlt(3,'Bank',80), {id:'frueh', date: RK_JETZT - 3600000, xp:0, pr:1, entries: rkEn('Bank', 85)}],
      () => eq(rekordeDerEinheit(rkEn('Bank', 95), RK_JETZT), 0)));
  t('Rekord: frueher am Tag ohne Rekord, jetzt geschlagen = einer', () =>
    rkMit([rkAlt(3,'Bank',80), {id:'frueh', date: RK_JETZT - 3600000, xp:0, pr:0, entries: rkEn('Bank', 75)}],
      () => eq(rekordeDerEinheit(rkEn('Bank', 85), RK_JETZT), 1)));
  t('Rekord: am ersten Tag auch in der zweiten Einheit keiner', () =>
    rkMit([{id:'frueh', date: RK_JETZT - 3600000, xp:0, pr:0, entries: rkEn('Bank', 60)}],
      () => eq(rekordeDerEinheit(rkEn('Bank', 70), RK_JETZT), 0)));
  t('Rekord: der Aufwaermsatz zaehlt nicht mit', () =>
    rkMit([rkAlt(3,'Bank',80)], () => eq(rekordeDerEinheit([{ name:'Bank',
      sets:[{warm:true, done:true, weight:100, reps:5}, {done:true, weight:70, reps:5}] }], RK_JETZT), 0)));
  t('Rekord: ein nicht gemachter Satz zaehlt nicht', () =>
    rkMit([rkAlt(3,'Bank',80)], () => eq(rekordeDerEinheit([{ name:'Bank',
      sets:[{done:false, weight:100, reps:5}] }], RK_JETZT), 0)));
  t('Rekord: eine spaetere Einheit ist kein Vorher', () =>
    rkMit([rkAlt(3,'Bank',80), rkAlt(-2,'Bank',120)], () => eq(rekordeDerEinheit(rkEn('Bank', 85), RK_JETZT), 1)));

  // ================================================ Tagesaufgaben
  // Der Deckel ist hier die ganze Idee: Aufgaben schieben an, sie tragen nicht.
  // 🔴 Seit dem 29.08.2026 kommt eine zweite Regel dazu, Karls Ansage: „man kann nicht jeden
  // Tag XP kriegen fuer wenn man was gemacht hat, weil an manchen Tagen machst du ja nichts."
  // JEDE verbliebene Aufgabe verlangt eine Handlung -- „App geoeffnet" ist ersatzlos raus.
  /* ➡️ 25 -> 40 am 03.09.2026, Karls Werte: Reingeschaut 5 · Mahlzeit 10 · Gewicht 10 ·
     Trainiert 15. Die Zahl steht hier als eigene Pruefung, damit ein Verschieben der
     Werte auffaellt und nicht stillschweigend durchgeht.
     ➡️ 40 -> 35 am 12.09.2026, Karls Ansage: „Gewicht eintragen soll nur 5 xp geben am
     Tag." Gewicht 10 -> 5, alles andere unveraendert. */
  /* ➡️ 35 -> 135 am 16.09.2026, Karls Ansage: „Schritte zaehlen ab jetzt in xp rein ein
     festes Ziel 10k Schritte am Tag gibt 100xp." Fuenfte Aufgabe, und mit Abstand die
     groesste -- deshalb steht die Zahl hier weiter einzeln. */
  t('Aufgaben bringen hoechstens 125 XP am Tag', () => eq(AUFGABEN_MAX, 125));   // Mahlzeit (10) seit v0.129 raus
  t('Die vier Aufgaben tragen Karls Werte', () => {
    const soll = { auf:5, gewicht:5, train:15, schritte:100 };   // Mahlzeit seit v0.129 raus
    const ist = {}; AUFGABEN.forEach(a => ist[a.id] = a.xp);
    for(const k in soll) if(ist[k] !== soll[k]) return k + ' gibt ' + ist[k] + ' statt ' + soll[k];
    return AUFGABEN.length === 4 || AUFGABEN.length + ' Aufgaben statt vier';
  });
  /* 🔴 Die Aufgabe fuers Oeffnen war vom 29.08. bis 03.09.2026 draussen und ist auf Karls
     Ansage zurueck. Geprueft wird nicht nur, dass sie in der Liste steht -- sondern dass
     der Start sie auch abhakt. Genau daran hing es damals: die Aufrufstelle. */
  t('Das Oeffnen hakt Reingeschaut ab', () => {
    const aV = profile.aufgaben, xV = profile.xp;
    profile.aufgaben = { tag:'', fertig:{} };
    const vorher = profile.xp;
    aufgabeErledigen('auf');
    const delta = profile.xp - vorher, fertig = aufgabeFertig('auf');
    profile.aufgaben = aV; profile.xp = xV;
    return (fertig && delta === 5) || 'fertig=' + fertig + ' delta=' + delta;
  });
  t('Der Start ruft das Abhaken wirklich auf', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    /* ⚠️ An der Quelle geprueft und nicht ueber einen echten Start: der Start setzt die
       ganze App neu auf. Gesucht wird der Aufruf in der Startfolge, nicht irgendwo. */
    const i = q.indexOf('startAnsicht(view, comebackPruefen()');
    if(i < 0) return 'die Startfolge sieht anders aus als erwartet';
    return q.slice(i, i + 300).indexOf("aufgabeErledigen('auf')") >= 0
      || 'der Start hakt Reingeschaut nicht ab';
  });

  /* ================= Widgets in den Einstellungen (13.09.2026) =================
     Karls Ansage: Ueberschrift „Widgets", die Namen als normaler Text, keine Saetze darunter. */
  const widgetBlock = () => {
    const v = view, seV = session;
    session = {user:{id:'test', username:'karl'}, expires_at: Date.now()+3600e3, access_token:'x'};
    view = 'settings'; renderSettings();
    const el = app.querySelector('[data-block="widgets"]');
    const h = el ? el.innerHTML : null;
    view = v; session = seV;
    return h;
  };
  t('Der Widget-Kasten heisst Widgets', () => {
    const h = widgetBlock(); if (h === null) return 'kein Widget-Kasten';
    if (h.indexOf('Erinnerungen auf der Startseite') > -1) return 'die alte Ueberschrift steht noch da';
    return />Widgets</.test(h) || 'keine Ueberschrift „Widgets"';
  });
  t('Die Widget-Namen stehen als normaler Text, ohne Saetze darunter', () => {
    const h = widgetBlock(); if (h === null) return 'kein Widget-Kasten';
    const d = document.createElement('div'); d.innerHTML = h;
    if (d.querySelector('b')) return 'da ist noch etwas fett: ' + d.querySelector('b').textContent;
    if (d.querySelectorAll('.tiny.muted').length !== 1) return d.querySelectorAll('.tiny.muted').length + ' kleine graue Texte statt nur der Ueberschrift';
    const namen = ['Heute wiegen', 'Schritte gestern'].filter(n => h.indexOf(n) < 0);
    return namen.length === 0 || 'es fehlt: ' + namen.join(', ');
  });
  /* ⚠️ Mit den Saetzen darf nicht der Schalter gehen -- er haengt am selben Stueck. */
  t('Beide Widget-Schalter sind noch da', () => {
    const h = widgetBlock(); if (h === null) return 'kein Widget-Kasten';
    const d = document.createElement('div'); d.innerHTML = h;
    return eq(d.querySelectorAll('[role="switch"]').length, 2);
  });

  /* ================= Die Seite „Wofuer es XP gibt" (12.09.2026) =================
     Karls Ansage: „Ich brauche eine Liste von xp die man bekommen kann einfach so und wie
     in der app unter Einstellungen bitte." */
  const xpSeite = () => { const v = view; view = 'xpliste'; renderXPListe();
                          const h = app.innerHTML; view = v; return h; };
  /* ⚠️ Liest EINEN der drei Kaesten, nicht die Seite. Eine Textsuche ueber das ganze Bild
     findet „100" auch bei drei Erfolgen -- die erste Fassung dieser Pruefungen war genau
     deshalb wertlos und ihre Gegenprobe blieb gruen. */
  const xpBlock = (h, name) => {
    const d = document.createElement('div'); d.innerHTML = h;
    const el = d.querySelector('[data-xp-block="' + name + '"]');
    return el ? el.innerHTML : '';
  };

  t('Aus den Einstellungen fuehrt ein Weg zur XP-Liste', () => {
    // ⚠️ Die Einstellungen zeigen den angemeldeten Benutzer -- ohne Sitzung kein Bild.
    const v = view, seV = session;
    session = {user:{id:'test', username:'karl'}, expires_at: Date.now()+3600e3, access_token:'x'};
    view = 'settings'; renderSettings(); const h = app.innerHTML;
    view = v; session = seV;
    return h.includes('data-nav="xpliste"') || 'die Karte fehlt in den Einstellungen';
  });
  /* 🔴 Die Falle vom 11.09.2026, zweimal an einem Abend: eine neue Ansicht ohne Ast in
     `setNav()` laesst die untere Leiste UNMARKIERT stehen. Kaputt ist dabei nichts --
     es sieht nur aus, als waere man nirgends. */
  /* 🔴 HIER STAND ZUERST `an > 0` -- also „irgendein Reiter ist markiert". Die Gegenprobe
     (den `xpliste`-Ast aus `setNav()` entfernen) blieb damit GRUEN: ohne Ast faellt die
     Kette auf 'home' zurueck, und dann ist eben Home markiert. Die Pruefung haette die
     Falle vom 11.09. nicht gefunden -- sie hat nur nachgesehen, ob ueberhaupt etwas
     leuchtet.
     ➡️ Gefragt wird jetzt, WELCHER Reiter leuchtet. Die XP-Liste haengt unter dem Profil,
     also muss „profil" markiert sein und sonst keiner. */
  t('Auf der XP-Liste ist der Profil-Reiter markiert', () => {
    const v = view; view = 'xpliste'; setNav();
    const an = Array.from(document.querySelectorAll('#nav button.on')).map(b => b.dataset.nav);
    view = v; setNav();
    if(!an.length) return 'kein Reiter ist markiert';
    return an.join(',') === 'profil' || 'markiert ist: ' + an.join(',');
  });

  /* 🔴 DER KERN DIESER SEITE. Sie darf keine Zahl abschreiben, sondern muss die echten
     Werte zeigen -- sonst behauptet sie in drei Fassungen einen Stand, den es nicht mehr
     gibt, und rot wird dabei nie etwas. Geprueft wird deshalb nicht „steht 5 da", sondern
     „steht DAS da, was in den Daten steht" -- und gleich darunter mit einem Wert, den es
     in der App gar nicht gibt. */
  t('Die XP-Liste nennt die Betraege der Tagesaufgaben', () => {
    const b = xpBlock(xpSeite(), 'taeglich');
    if(!b) return 'der Kasten „Jeden Tag" fehlt';
    const fehlt = AUFGABEN.filter(a => b.indexOf('+' + a.xp + ' XP') < 0 || b.indexOf(a.name) < 0);
    if(fehlt.length) return 'fehlt: ' + fehlt.map(a=>a.name).join(', ');
    return b.indexOf(String(AUFGABEN_MAX) + ' XP') > -1 || 'der Tagesdeckel fehlt';
  });
  t('Die XP-Liste ist nicht abgeschrieben, sondern gerechnet', () => {
    const a = AUFGABEN.find(x => x.id === 'gewicht'), alt = a.xp;
    a.xp = 37;                                    // eine Zahl, die es in der App nirgends gibt
    const b = xpBlock(xpSeite(), 'taeglich');
    a.xp = alt;
    return b.indexOf('+37 XP') > -1 || 'die Seite zeigt einen festen Wert statt des echten';
  });
  /* ⚠️ Gesucht wird die gerenderte Zeile („+25 XP"), nicht die blanke Zahl -- und nur im
     Trainings-Kasten. Beides zusammen macht den Unterschied zwischen einer Pruefung und
     einer Zufallsbegegnung mit derselben Ziffer. */
  t('Die XP-Liste nennt die Betraege des Trainings', () => {
    const b = xpBlock(xpSeite(), 'training');
    if(!b) return 'der Kasten „Für ein Training" fehlt';
    const fehlt = [['Einheit', '+' + XP_EINHEIT + ' XP'], ['Satz', '+' + XP_SATZ + ' XP'],
                   ['Rekord', '+' + XP_REKORD + ' XP'], ['Volumenstufe', '+' + XP_VOL_JE_STUFE + ' XP'],
                   ['Volumendeckel', 'höchstens ' + VOL_XP_MAX + ' XP']]
      .filter(([n,x]) => b.indexOf(x) < 0);
    return fehlt.length === 0 || 'fehlt: ' + fehlt.map(f=>f[0]).join(', ');
  });
  /* ⚠️ Dieselbe Rechnung wie `sessXP()` -- und zwar aus denselben Konstanten. Waeren es
     zwei Rechnungen, pruefte diese Zeile nur, dass ich zweimal dasselbe getippt habe. */
  t('Die Betraege der Seite sind die, mit denen sessXP rechnet', () => {
    const en = [{name:'X', sets:[{done:true, weight:100, reps:10},{done:true, weight:100, reps:10}]}];
    const soll = XP_EINHEIT + 2*XP_SATZ + 1*XP_REKORD + volXP(en);
    return eq(sessXP(en, 1), soll);
  });
  t('Die XP-Liste fuehrt alle Erfolge auf', () => {
    const b = xpBlock(xpSeite(), 'erfolge');
    if(!b) return 'der Kasten „Erfolge" fehlt';
    const fehlt = ERFOLGE.filter(e => b.indexOf(e.name) < 0);
    return fehlt.length === 0 || fehlt.length + ' Erfolge fehlen: ' + fehlt.map(e=>e.name).join(', ');
  });
  /* ⚠️ Die drei Rang-Erfolge geben 0 XP (sonst gaebe es Punkte dafuer, genug Punkte zu
     haben). „+0 XP" waere eine Zusage, die nichts einbringt -- deshalb ein Strich. */
  t('Erfolge ohne XP stehen mit Strich statt mit +0', () => {
    const b = xpBlock(xpSeite(), 'erfolge');
    if(!ERFOLGE.some(e => !e.xp)) return 'es gibt gar keinen Erfolg ohne XP mehr';
    return b.indexOf('+0 XP') < 0 || 'da steht „+0 XP"';
  });

  /* 🔴 Die Gegenprobe zur Aufteilung vom 03.09.2026: „Mahlzeit" und „Gewicht" sind zwei
     eigene Aufgaben, und die eine abzuhaken laesst die andere offen. Vorher war es eine
     Aufgabe, die beides abdeckte -- wer wog, sah nicht mehr, dass das Essen fehlt. */
  t('Sammel-Aufgabe und Mahlzeit sind raus, Gewicht bleibt', () => {
    const ids = AUFGABEN.map(a=>a.id);
    if(ids.indexOf('ein') >= 0) return 'die alte Sammel-Aufgabe steht noch da';
    if(ids.indexOf('mahlzeit') >= 0) return 'die Mahlzeit-Aufgabe steht noch da (Essen ist seit v0.129 raus)';
    return ids.indexOf('gewicht')>=0 || 'ids: ' + ids.join(',');
  });
  /* 🔴 12.09.2026, Karls Ansage: „Und Gewicht und Mahlzeit tauschen bei den Daily
     Aufgaben." Die Reihenfolge in AUFGABEN IST die Reihenfolge auf dem Bildschirm --
     `renderHome()` laeuft die Liste schlicht durch.
     ⚠️ Deshalb steht sie hier als Pruefung und nicht nur im Kommentar: eine Anordnung,
     die Karl entschieden hat, kann sonst beim naechsten Anfassen der Liste still
     zurueckrutschen, und auf dem Bildschirm faellt eine vertauschte Zeile niemandem auf,
     der nicht genau danach sucht. */
  /* ➡️ 16.09.2026: „schritte" kommt hinten dazu. Die Reihenfolge der ersten vier ist
     unveraendert Karls Entscheidung vom 12.09. -- der Platz der fuenften ist MEINE
     Begruendung (die Liste steigt nach Wert), nicht seine Ansage. */
  t('Die Tagesaufgaben stehen in Karls Reihenfolge', () => {
    return eq(AUFGABEN.map(a=>a.id).join(','), 'auf,gewicht,train,schritte');
  });
  /* Und dass die Karte sie WIRKLICH in dieser Folge zeichnet -- die Liste allein waere
     das Teil, nicht der Einbau.
     ⚠️ Die Karte „Heute" steht im ERFOLGE-Reiter, nicht auf Home. Beim Schreiben dieser
     Pruefung stand hier zuerst `view='home'`, und sie meldete „Gewicht oder Mahlzeit steht
     nicht auf der Karte" -- richtig gemeldet, nur ueber die falsche Seite. */
  t('Die Karte Heute zeichnet sie in derselben Folge', () => {
    const v = view; view = 'erfolge'; renderErfolge(); const h = app.innerHTML; view = v;
    const pos = n => h.indexOf('>' + n + '<');
    const g = pos('Gewicht'), m = pos('Trainiert');
    if (g < 0 || m < 0) return 'Gewicht oder Trainiert steht nicht auf der Karte';
    if (pos('Mahlzeit') >= 0) return 'Mahlzeit steht noch auf der Karte';
    return g < m || 'Trainiert steht vor Gewicht';
  });
  t('Gewicht eintragen laesst die Trainings-Aufgabe offen', () => {
    const aV = profile.aufgaben, xV = profile.xp;
    profile.aufgaben = { tag:'', fertig:{} };
    aufgabeErledigen('gewicht');
    const mOffen = !aufgabeFertig('train'), gFertig = aufgabeFertig('gewicht');
    profile.aufgaben = aV; profile.xp = xV;
    return (mOffen && gFertig) || 'Training offen=' + mOffen + ' Gewicht fertig=' + gFertig;
  });
  /* ➡️ Diese Pruefung stand vom 29.08. bis zum 03.09.2026 andersherum da: sie verlangte,
     dass es KEINE Aufgabe fuers blosse Oeffnen gibt (Karls Ansage damals). Am 03.09. hat
     Karl sie zurueckgeholt und den Wert selbst gesetzt.
     ✅ **Sie hat dabei getan, wofuer sie da war** -- der Umbau lief rot, statt still
     durchzugehen. Eine umgedrehte Entscheidung soll auffallen, nicht durchrutschen.
     ⚠️ Geprueft wird weiterhin BEIDES -- Liste und Aufrufstelle. Eine Aufgabe, die in
     AUFGABEN steht, aber nirgends abgehakt wird, waere eine Zeile ohne Wirkung: sie
     stuende dauerhaft grau da und niemand wuesste warum. */
  t('Reingeschaut steht in der Liste und wird auch abgehakt', () => {
    const a = AUFGABEN.find(x => x.id === 'auf');
    if (!a) return 'Reingeschaut fehlt in der Liste';
    if (a.xp !== 5) return 'Reingeschaut gibt ' + a.xp + ' statt 5 XP';
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return q.indexOf("aufgabeErledigen('auf')") >= 0
      || 'die App hakt „Reingeschaut" nirgends ab';
  });
  /* 🔴 16.09.2026 NEU GEFASST, und das ist eine inhaltliche Entscheidung, keine Reparatur.
     Die Pruefung verlangte: eine Einheit >= 5x ALLE Tagesaufgaben. Mit den 100 XP fuer
     10.000 Schritte (Karls Ansage von heute) schlug sie an: 240 XP gegen 135 XP.

     ⚠️ **Sie hatte recht, und trotzdem war die Grenze die falsche.** Der Einwand, den sie
     bewacht, ist Karls vom 29.08.2026: *„man kann nicht jeden Tag XP kriegen fuer wenn man
     was gemacht hat, weil an manchen Tagen machst du ja nichts."* Das richtet sich gegen
     **XP fuers Nichtstun** -- gegen „App geoeffnet", nicht gegen 10.000 Schritte.
     10.000 Schritte SIND etwas. Sie in denselben Topf zu werfen wie „reingeschaut", nur
     weil beides Tagesaufgaben sind, waere die bequeme Lesart gewesen.

     ➡️ Gewacht wird ab jetzt ueber die Aufgaben OHNE eigene Leistung (auf, gewicht,
     mahlzeit = 20 XP). Die Schwelle 5x bleibt unveraendert.
     ➡️ Und eine zweite Pruefung kommt dazu, die es vorher nicht brauchte: in einer
     TRAININGS-App muss Training mehr wert sein als Gehen. */
  const AUFG_OHNE_LEISTUNG = ['auf','gewicht'];   // 'mahlzeit' seit v0.129 raus
  t('Eine Einheit ist ein Vielfaches der XP fuers blosse Eintragen wert', () => {
    const einheit = sessXP(einheitMit(12, 100, 2, 2), 2);
    const gratis = AUFGABEN.filter(a => AUFG_OHNE_LEISTUNG.includes(a.id))
                           .reduce((n,a) => n + a.xp, 0);
    if (gratis !== 10) return 'die Gratis-Aufgaben geben ' + gratis + ' statt 10 XP';
    return einheit >= gratis * 5
      || 'Einheit ' + einheit + ' XP gegen ' + gratis + ' XP ohne Leistung - zu nah beieinander';
  });
  t('Eine Einheit ist mehr wert als 10.000 Schritte', () => {
    const einheit = sessXP(einheitMit(12, 100, 2, 2), 2);
    const schritte = AUFGABEN.find(a => a.id === 'schritte').xp;
    return einheit > schritte
      || 'Gehen (' + schritte + ' XP) bringt mindestens so viel wie Training (' + einheit + ' XP)';
  });
  t('Eine erledigte Aufgabe gibt ihre XP', () => {
    profile.aufgaben = { tag:'', fertig:{} };
    const vorher = profile.xp;
    const gab = aufgabeErledigen('gewicht');
    const delta = profile.xp - vorher;
    profile.aufgaben = { tag:'', fertig:{} }; profile.xp = vorher;
    return (gab && delta === 5) || 'gab=' + gab + ' delta=' + delta;
  });
  t('Dieselbe Aufgabe zweimal am Tag zaehlt nur einmal', () => {
    profile.aufgaben = { tag:'', fertig:{} };
    const vorher = profile.xp;
    aufgabeErledigen('gewicht');
    const nochmal = aufgabeErledigen('gewicht');
    const delta = profile.xp - vorher;
    profile.aufgaben = { tag:'', fertig:{} }; profile.xp = vorher;
    return (nochmal === false && delta === 5) || 'nochmal=' + nochmal + ' delta=' + delta;
  });
  t('Eine unbekannte Aufgabe gibt nichts', () => {
    const vorher = profile.xp;
    const gab = aufgabeErledigen('gibtsnicht');
    const delta = profile.xp - vorher;
    profile.xp = vorher;
    return (gab === false && delta === 0) || 'gab=' + gab + ' delta=' + delta;
  });

  // ================================================ Erfolge
  t('Der Katalog hat Eintraege und jeder ist vollstaendig', () => {
    const kaputt = ERFOLGE.filter(e => !e.id || !e.name || !e.gr || !(e.ziel > 0) || typeof e.ist !== 'function');
    return (ERFOLGE.length >= 10 && kaputt.length === 0) || kaputt.length + ' unvollstaendig';
  });
  t('Erfolgs-Kennungen sind eindeutig', () => {
    const ids = ERFOLGE.map(e => e.id);
    return eq(new Set(ids).size, ids.length);
  });
  // Nichts wird gespeichert, alles gerechnet. Ein gespeicherter Erfolg haengt nach einer
  // korrigierten Einheit in der Luft - dann steht ein Haken an etwas, das die Daten nicht
  // mehr hergeben. Dieselbe Entscheidung wie beim Essens-Serienrekord.
  t('Ohne Einheiten ist nichts geschafft, was Einheiten braucht', () => {
    const merk = sessions; sessions = [];
    const offen = erfolgOffen(ERFOLGE.find(e => e.id === 'e1'));
    sessions = merk;
    return offen || 'Erste Einheit gilt als geschafft, obwohl es keine gibt';
  });
  t('Mit einer Einheit ist der erste Erfolg da', () => {
    const merk = sessions;
    sessions = [{ id:'x', date:Date.now(), entries:einheitMit(3, 50, 5, 0), xp:100, pr:0 }];
    const offen = erfolgOffen(ERFOLGE.find(e => e.id === 'e1'));
    sessions = merk;
    return !offen || 'Erste Einheit gilt nicht als geschafft';
  });
  // 🔴 besteWochenSerie, NICHT wochenSerie. Letztere gibt es schon und meint die Serie BIS
  // HEUTE (die Flamme auf der Startseite). Beim ersten Bauen hiess die neue genauso und
  // wurde still ueberschrieben - diese Pruefung hat es gefunden.
  t('Die laengste Wochenserie zaehlt auch weit zurueckliegende', () => {
    const merk = sessions, W = 604800000, t0 = Date.UTC(2026, 0, 8);
    sessions = [t0, t0+W, t0+2*W, t0+4*W].map((d,i) => ({ id:'w'+i, date:d, entries:[], xp:0 }));
    const serie = besteWochenSerie();
    sessions = merk;
    return eq(serie, 3);           // drei am Stueck, dann eine Luecke
  });
  t('Die beste Woche zaehlt Einheiten, nicht Wochen', () => {
    const merk = sessions, T = 86400000, t0 = Date.UTC(2026, 0, 8);
    sessions = [t0, t0+T, t0+2*T, t0+30*T].map((d,i) => ({ id:'b'+i, date:d, entries:[], xp:0 }));
    const best = besteWoche();
    sessions = merk;
    return eq(best, 3);
  });

  // ================================================ XP fuer Erfolge (v32)
  // 🔴 Karls Einwand, und er ist der Kern: "aber nicht fuer Erfolge in Hinsicht auf Level".
  // Ein Erfolg fuer Level 25, der XP gibt, ist ein Kreis - die Belohnung fuers Leveln waeren
  // Level. Bei Gigachad waere es sogar folgenlos, weil darueber nichts mehr kommt.
  t('Rang-Erfolge geben keine XP', () => {
    const rang = ERFOLGE.filter(e => e.gr === 'Rang');
    const mitXP = rang.filter(e => e.xp);
    return (rang.length === 3 && mitXP.length === 0)
      || 'diese Rang-Erfolge geben XP: ' + mitXP.map(e => e.name).join(', ');
  });
  t('Alle anderen Erfolge geben XP', () => {
    const ohne = ERFOLGE.filter(e => e.gr !== 'Rang' && !(e.xp > 0));
    return ohne.length === 0 || 'ohne XP: ' + ohne.map(e => e.name).join(', ');
  });
  // ⚠️ Die Regel dahinter, damit sie beim naechsten Erfolg nicht vergessen wird: ein Erfolg
  // gibt XP, wenn er NICHT in XP gemessen wird.
  t('Kein Erfolg belohnt das, woran er sich misst', () => {
    const kreis = ERFOLGE.filter(e => e.xp > 0 && e.ist === undefined);
    const rangMitXP = ERFOLGE.filter(e => e.xp > 0 && e.gr === 'Rang');
    return (kreis.length === 0 && rangMitXP.length === 0) || 'Kreis gefunden';
  });

  t('Ein erfuellter Erfolg wird ausgezahlt', () => {
    const merkS = sessions, merkE = profile.erfolge, merkX = profile.xp;
    sessions = [{ id:'a1', date:Date.now(), entries:einheitMit(3, 50, 5, 0), xp:100, pr:0 }];
    profile.erfolge = {};
    const neu = erfolgeAuszahlen();
    const delta = profile.xp - merkX;
    const dabei = neu.some(e => e.id === 'e1');
    sessions = merkS; profile.erfolge = merkE; profile.xp = merkX;
    return (dabei && delta > 0) || 'dabei=' + dabei + ' delta=' + delta;
  });
  // ⚠️ Ohne die Liste "schon ausgezahlt" gaebe es bei JEDEM App-Start dieselben XP nochmal.
  // Das ist die einzige Stelle im ganzen Erfolgs-Teil, an der etwas gespeichert wird.
  t('Derselbe Erfolg wird nicht zweimal ausgezahlt', () => {
    const merkS = sessions, merkE = profile.erfolge, merkX = profile.xp;
    sessions = [{ id:'a1', date:Date.now(), entries:einheitMit(3, 50, 5, 0), xp:100, pr:0 }];
    profile.erfolge = {};
    erfolgeAuszahlen();
    const nachErstem = profile.xp;
    const nochmal = erfolgeAuszahlen();
    const delta = profile.xp - nachErstem;
    sessions = merkS; profile.erfolge = merkE; profile.xp = merkX;
    return (nochmal.length === 0 && delta === 0) || 'nochmal=' + nochmal.length + ' delta=' + delta;
  });
  t('Ein unerfuellter Erfolg wird nicht ausgezahlt', () => {
    const merkS = sessions, merkE = profile.erfolge, merkX = profile.xp;
    sessions = []; profile.erfolge = {};
    const neu = erfolgeAuszahlen();
    const delta = profile.xp - merkX;
    sessions = merkS; profile.erfolge = merkE; profile.xp = merkX;
    return (neu.length === 0 && delta === 0) || 'neu=' + neu.length + ' delta=' + delta;
  });
  // ⚠️ Nichts wird zurueckgenommen. Wer eine Einheit korrigiert und unter eine Schwelle
  // rutscht, behaelt die XP - gleiche Linie wie bei sessRecalc: lieber ein alter Wert stehen
  // als ein geratener abgezogen.
  t('Ausgezahlte XP werden nicht zurueckgenommen', () => {
    const merkS = sessions, merkE = profile.erfolge, merkX = profile.xp;
    sessions = [{ id:'a1', date:Date.now(), entries:einheitMit(3, 50, 5, 0), xp:100, pr:0 }];
    profile.erfolge = {};
    erfolgeAuszahlen();
    const nachAuszahlung = profile.xp;
    sessions = [];                       // Einheit weg - der Erfolg gilt nicht mehr
    erfolgeAuszahlen();
    const jetzt = profile.xp;
    sessions = merkS; profile.erfolge = merkE; profile.xp = merkX;
    return eq(jetzt, nachAuszahlung);
  });
  // ================================================ Erfolge v33 (27.08.2026)
  // Karls drei Einwaende am Katalog: 500 t zu viel, 13 Wochen zu viel und unfair bei
  // Krankheit, und der Admin soll alles freischalten koennen.

  const WOCHE = 604800000;
  // Baut Einheiten in den genannten Wochen-Abstaenden (0 = diese Woche, 1 = vorige, ...).
  const wochenWie = (...abstaende) => abstaende.map((w, i) =>
    ({ id:'w'+i, date: wochenStart(Date.now()) - w*WOCHE + 86400000, entries:[], xp:0, pr:0 }));

  t('Volumen-Erfolg steht auf 250 t, nicht auf 500 t', () => {
    const v4 = ERFOLGE.find(e => e.id === 'v4');
    return eq(v4.ziel, 250000);
  });
  t('Der lange Dranbleiben-Erfolg steht auf 8 Wochen', () => {
    const d3 = ERFOLGE.find(e => e.id === 'd3');
    return eq(d3.ziel, 8);
  });
  // 🔴 Karls eigentlicher Einwand war nicht die Zahl, sondern die Haerte: eine Grippe
  // reisst die Serie ab, und dann bestraft der Erfolg Krankheit statt fehlenden Willen.
  t('Eine ausgefallene Woche reisst die Serie nicht ab', () => {
    const merk = sessions;
    sessions = wochenWie(5, 4, 3, 1, 0);          // Woche 2 fehlt
    const mitJoker = besteWochenSerieJoker();
    const streng   = besteWochenSerie();
    sessions = merk;
    // Fuenf trainierte Wochen, eine Luecke dazwischen ueberbrueckt. Streng gezaehlt reisst
    // die Serie an der Luecke und die laengste bleibt bei drei.
    return (mitJoker === 5 && streng === 3) || 'Joker=' + mitJoker + ' streng=' + streng;
  });
  // ⚠️ Verziehen heisst verziehen, nicht geschenkt: die Pausenwoche zaehlt nicht mit.
  t('Die Pausenwoche zaehlt nicht als trainierte Woche', () => {
    const merk = sessions;
    sessions = wochenWie(2, 0);                   // trainiert, Pause, trainiert
    const r = besteWochenSerieJoker();
    sessions = merk;
    return eq(r, 2);
  });
  // ⚠️ Ohne diese Grenze waere aus dem Erfolg "irgendwann mal acht Wochen trainiert"
  // geworden, und das misst gar nichts mehr.
  t('Zwei Wochen am Stueck reissen die Serie doch ab', () => {
    const merk = sessions;
    sessions = wochenWie(6, 5, 4, 1, 0);          // zwei Wochen Luecke
    const r = besteWochenSerieJoker();
    sessions = merk;
    return eq(r, 3);
  });
  t('Nur EINE Luecke wird verziehen, nicht jede zweite Woche', () => {
    const merk = sessions;
    sessions = wochenWie(6, 4, 2, 0);             // jede zweite Woche
    const r = besteWochenSerieJoker();
    sessions = merk;
    return eq(r, 2);
  });
  t('Der strenge Vier-Wochen-Erfolg bleibt streng', () => {
    const d2 = ERFOLGE.find(e => e.id === 'd2');
    return d2.ist === besteWochenSerie || 'd2 zaehlt nicht mehr streng';
  });
  /* 🔴 Nachgetragen am 27.08.2026, weil die Gegenprobe NICHT gebissen hat: d3 wieder auf
     die strenge Zaehlung zurueckzubauen liess keine einzige Pruefung umfallen. Alle Joker-
     Pruefungen riefen `besteWochenSerieJoker()` direkt auf, und die Ziel-Pruefung sah nur die
     Zahl 8. Damit war zwar die Zaehlung geprueft, aber nicht, dass der Erfolg sie benutzt --
     also genau die Verbindung, um die es Karl ging. */
  t('Der lange Erfolg benutzt die verzeihende Zaehlung wirklich', () => {
    const d3 = ERFOLGE.find(e => e.id === 'd3');
    if (d3.ist !== besteWochenSerieJoker) return 'd3 zaehlt streng statt verzeihend';
    const merk = sessions;
    sessions = wochenWie(8, 7, 6, 5, 3, 2, 1, 0);   // acht Wochen, eine Luecke
    const offen = erfolgOffen(d3);
    sessions = merk;
    return offen === false || 'mit einer Krankheitswoche bleibt der Erfolg verschlossen';
  });

  /* ---- Weg B: mehr Dranbleiben-Stufen (15.09.2026, Karls Wahl) ----
     12 und 16 Wochen, dieselbe verzeihende Zaehlung wie „Acht Wochen". */
  t('Es gibt die Stufen 12 und 16 Wochen, mit Symbol und steigender XP', () => {
    const d3 = ERFOLGE.find(e => e.id === 'd3'), d4 = ERFOLGE.find(e => e.id === 'd4'),
          d5 = ERFOLGE.find(e => e.id === 'd5');
    if (!d4 || !d5) return 'd4 oder d5 fehlt';
    if (d4.ziel !== 12 || d5.ziel !== 16) return 'Ziele: ' + d4.ziel + '/' + d5.ziel;
    if (d4.gr !== 'Dranbleiben' || d5.gr !== 'Dranbleiben') return 'falsche Gruppe';
    if (!(d3.xp < d4.xp && d4.xp < d5.xp)) return 'XP steigen nicht: ' + [d3.xp, d4.xp, d5.xp].join(' / ');
    /* ⚠️ Zwei gleiche Symbole im Katalog lesen sich als derselbe Erfolg. */
    const andere = ERFOLGE.filter(e => e.id !== 'd4' && e.id !== 'd5').map(e => e.svg);
    if (andere.indexOf(d4.svg) > -1 || andere.indexOf(d5.svg) > -1 || d4.svg === d5.svg)
      return 'ein Symbol ist doppelt: ' + d4.svg + '/' + d5.svg;
    return !!(ERFOLG_SVG[d4.svg] && ERFOLG_SVG[d5.svg]) || 'Symbol fehlt im Vorrat';
  });
  /* 🔴 Dieselbe Lehre wie bei d3 am 27.08.: nicht nur die Zahl pruefen, sondern ob der
     Erfolg die verzeihende Zaehlung WIRKLICH benutzt -- am Stand, nicht am Funktionsnamen. */
  t('12 und 16 Wochen verzeihen eine Luecke und gehen an der richtigen Stelle auf', () => {
    const d4 = ERFOLGE.find(e => e.id === 'd4'), d5 = ERFOLGE.find(e => e.id === 'd5');
    if (!d4 || !d5) return 'd4 oder d5 fehlt';
    const merk = sessions, frei = settings.devAllErfolge; settings.devAllErfolge = false;
    const bis = n => { const a = []; for (let i = 0; i <= n; i++) a.push(i); return a; };
    /* 12 trainierte Wochen mit einer Luecke: Wochen 0..12 ohne Woche 5. */
    sessions = wochenWie(...bis(12).filter(w => w !== 5).reverse());
    const z12 = erfolgOffen(d4), z16a = erfolgOffen(d5);
    /* 11 trainierte Wochen: d4 muss noch zu sein. */
    sessions = wochenWie(...bis(10).reverse());
    const z11 = erfolgOffen(d4);
    /* 16 trainierte Wochen mit einer Luecke. */
    sessions = wochenWie(...bis(16).filter(w => w !== 9).reverse());
    const z16 = erfolgOffen(d5);
    sessions = merk; settings.devAllErfolge = frei;
    if (z12 !== false) return '12 Wochen mit einer Krankheitswoche: d4 bleibt zu';
    if (z16a !== true) return 'd5 geht schon bei 12 Wochen auf';
    if (z11 !== true) return 'd4 geht schon bei 11 Wochen auf';
    return z16 === false || '16 Wochen mit einer Krankheitswoche: d5 bleibt zu';
  });

  // ---- Admin: alle Erfolge freischalten ----
  t('Der Admin-Schalter zeigt alle Erfolge als geschafft', () => {
    const merkS = sessions, merkD = settings.devAllErfolge;
    sessions = [];
    settings.devAllErfolge = true;
    const alle = erfolgeGeschafft();
    settings.devAllErfolge = merkD; sessions = merkS;
    return eq(alle, ERFOLGE.length);
  });
  // 🔴 Die wichtigste Pruefung dieses Blocks. Ohne die Sperre haette ein Klick 8.050 XP
  // ins Profil geschrieben - und zurueckgenommen wird hier nichts.
  t('Der Admin-Schalter zahlt keine XP aus', () => {
    const merkS = sessions, merkD = settings.devAllErfolge, merkE = profile.erfolge, merkX = profile.xp;
    sessions = []; profile.erfolge = {}; settings.devAllErfolge = true;
    const neu = erfolgeAuszahlen();
    const delta = profile.xp - merkX;
    settings.devAllErfolge = merkD; sessions = merkS; profile.erfolge = merkE; profile.xp = merkX;
    return (neu.length === 0 && delta === 0) || 'neu=' + neu.length + ' delta=' + delta;
  });
  // ⚠️ Sonst haengt eine goldene 22 an der Leiste und Karl sucht 22 Erfolge, die er nie
  // freigeschaltet hat.
  t('Die goldene Zahl zaehlt nur echte Erfolge, nicht den Admin-Schalter', () => {
    const merkS = sessions, merkD = settings.devAllErfolge, merkG = profile.erfolgeGesehen;
    sessions = []; profile.erfolgeGesehen = {};
    settings.devAllErfolge = false; const ohne = erfolgeNeu().length;
    settings.devAllErfolge = true;  const mit  = erfolgeNeu().length;
    settings.devAllErfolge = merkD; sessions = merkS; profile.erfolgeGesehen = merkG;
    // Nicht "null neu" - was echt verdient ist, darf durchaus neu sein. Der Schalter darf
    // die Zahl nur nicht aufblaehen.
    return eq(mit, ohne);
  });

  // ---- Was ist neu? ----
  // ⚠️ Beim Umstieg auf v33 darf NICHT alles Verdiente als neu aufleuchten - sonst ist
  // die goldene Zahl entwertet, bevor sie das erste Mal etwas bedeutet.
  t('Beim ersten Start gilt Verdientes als gesehen, nicht als neu', () => {
    const merkS = sessions, merkG = profile.erfolgeGesehen;
    sessions = [{ id:'a1', date:Date.now(), entries:[], xp:0, pr:0 }];
    profile.erfolgeGesehen = null;
    erfolgeGesehenInit();
    const n = erfolgeNeu().length;
    profile.erfolgeGesehen = merkG; sessions = merkS;
    return eq(n, 0);
  });
  t('Ein frisch verdienter Erfolg zaehlt als neu', () => {
    const merkS = sessions, merkG = profile.erfolgeGesehen;
    sessions = []; profile.erfolgeGesehen = null;
    erfolgeGesehenInit();                        // noch nichts verdient
    sessions = [{ id:'a1', date:Date.now(), entries:[], xp:0, pr:0 }];
    const n = erfolgeNeu().length;
    profile.erfolgeGesehen = merkG; sessions = merkS;
    return n >= 1 || 'nichts als neu erkannt';
  });
  t('Nach dem Ansehen ist nichts mehr neu', () => {
    const merkS = sessions, merkG = profile.erfolgeGesehen, merkV = view;
    sessions = []; profile.erfolgeGesehen = null; erfolgeGesehenInit();
    sessions = [{ id:'a1', date:Date.now(), entries:[], xp:0, pr:0 }];
    view = 'erfolge'; renderErfolge();
    const n = erfolgeNeu().length;
    view = merkV; profile.erfolgeGesehen = merkG; sessions = merkS;
    return eq(n, 0);
  });

  t('Der Erfolg fuer 100 Wiegungen ist da und zaehlt Wiegungen', () => {
    const e = ERFOLGE.find(x => x.id === 'k3');
    if(!e) return 'kein Erfolg k3';
    if(e.ziel !== 100) return 'Ziel ist ' + e.ziel + ', nicht 100';
    const wV = profile.weights;
    /* 02.12.2026: mit Date.now() war die Pruefung zwischen 23 und 24 Uhr rot. Ueber die Zeitumstellung
       rutscht 23:xx Winterzeit auf 00:xx Sommerzeit, zwei Eintraege landen am selben Tag, es sind nur
       99 Tage. Mittags (gestern 12 Uhr als Anker) kann das nicht passieren. */
    const mittag = new Date().setHours(12, 0, 0, 0) - 864e5;
    profile.weights = new Array(99).fill(0).map((_, i) => ({ date: mittag - i*864e5, kg: 80 }));
    const bei99 = erfolgOffen(e);
    profile.weights.push({ date: mittag - 99*864e5, kg: 80 });
    const bei100 = erfolgOffen(e);
    profile.weights = wV;
    /* 🔴 Beide Richtungen: bei 99 muss er ZU sein. Ein Erfolg, der immer offen ist,
       besteht eine Pruefung, die nur „bei 100 auf" fragt. */
    return (bei99 === true && bei100 === false) || 'bei99 offen=' + bei99 + ' bei100 offen=' + bei100;
  });
  t('Das Symbol des neuen Erfolgs gibt es wirklich', () => {
    const e = ERFOLGE.find(x => x.id === 'k3');
    /* ⚠️ `erfolgSvg` faellt bei einem unbekannten Namen still auf `stern1` zurueck --
       ein Tippfehler im Symbolnamen waere also unsichtbar. Deshalb wird hier der
       Vorrat selbst gefragt, nicht die Ausgabe. */
    return !!ERFOLG_SVG[e.svg] || 'unbekanntes Symbol: ' + e.svg;
  });

  // ---- Das Board oben ----
  t('Das Board nennt den Gesamtstand, nicht nur eine Fussnote', () => {
    const merkV = view; view = 'erfolge'; renderErfolge();
    const txt = document.getElementById('app').textContent;
    const ring = document.querySelector('.erf-ring');
    view = merkV;
    return (!!ring && /% geschafft/.test(txt) && /Aus Erfolgen verdient/.test(txt))
      || 'ring=' + !!ring + ' txt=' + txt.slice(0, 120);
  });

  // ================================================ Plan-Link kuerzen (v33)
  // Karls Meldung: der Link fuellt gefuehlt ein A4-Blatt. Gemessen: 1.005 Zeichen.
  t('Der Packer ist in diesem Browser da', () => typeof CompressionStream === 'function' || 'kein CompressionStream');
  await tA('Der kurze Link ist deutlich kuerzer als der alte', async () => {
    const pr = activeProg();
    const lang = planCode(pr);
    const kurz = 'z' + (await packe(JSON.stringify(planNutzlast(pr))));
    return kurz.length < lang.length * 0.6
      || 'kurz=' + kurz.length + ' lang=' + lang.length;
  });
  // 🔴 Kuerzer nuetzt nichts, wenn beim Empfaenger ein anderer Plan ankommt.
  await tA('Der kurze Link bringt denselben Plan wieder heraus', async () => {
    const pr = activeProg();
    const roh = JSON.stringify(planNutzlast(pr));
    const zurueck = await entpacke(await packe(roh));
    return eq(zurueck, roh);
  });
  t('Aus dem kurzen Code wird wieder die alte Plan-Form', () => {
    const pr = activeProg();
    const p = v3ZuPlan(planNutzlast(pr));
    const echt = (pr.plans || []).filter(x => (x.exercises || []).some(e => e.name));
    if (!p) return 'v3ZuPlan hat null geliefert';
    if (p.p.length !== Math.min(10, echt.length)) return p.p.length + ' Trainings statt ' + echt.length;
    const erstes = p.p[0], quelle = echt[0];
    return (erstes.n === quelle.name && erstes.e.length === quelle.exercises.filter(e=>e.name).length)
      || 'erstes Training weicht ab';
  });
  // ⚠️ Ein Link, den Karl gestern verschickt hat, darf morgen nicht unbekannt sein.
  t('Alte v2-Links werden weiterhin gelesen', () => {
    const merk = planImport;
    const alt = planCode(activeProg());
    location.hash = '#p=' + alt;
    planImport = null; leseImportAusLink();
    const ok = !!planImport && Array.isArray(planImport.p) && planImport.p.length > 0;
    planImport = merk; location.hash = '';
    return ok || 'v2-Link nicht gelesen';
  });
  t('Ohne Vorwaermen bleibt der alte lange Link uebrig', () => {
    const pr = activeProg();
    planCodeCache.clear();
    const c = planCodeKurz(pr);
    return (c[0] !== 'z' && c === planCode(pr)) || 'unerwarteter Code: ' + c.slice(0, 12);
  });
  await tA('Vorgewaermt kommt der kurze Code heraus', async () => {
    const pr = activeProg();
    planCodeCache.clear();
    planCodeVorwaermen(pr);
    await new Promise(r => setTimeout(r, 60));
    const c = planCodeKurz(pr);
    return c[0] === 'z' || 'nicht vorgewaermt: ' + c.slice(0, 12);
  });
  /* 🔴 Auch nachgetragen, weil die Gegenprobe nicht gebissen hat: das Vorwaermen im
     render() abzuschalten liess nichts umfallen -- die Pruefung darueber rief `planCodeVor-
     waermen` selbst auf. Geprueft war damit der Packer, nicht der Ausloeser. Und ohne
     Ausloeser bekaeme Karl beim ersten Teilen still wieder den langen Link. */
  await tA('Das Zeichnen der Plan-Liste waermt den Code vor', async () => {
    const merkV = view, merkSess = session;
    // ⚠️ Ohne Anmeldung steigt render() sofort wieder aus (Anmeldeschirm) - dann
    // waere diese Pruefung gruen, ohne je am Vorwaermen vorbeigekommen zu sein.
    if(!session) session = { access_token:'test' };
    planCodeCache.clear();
    view = 'training'; render();   // v0.148: die Plan-Liste steht im Reiter Training
    await new Promise(r => setTimeout(r, 80));
    const gefuellt = planCodeCache.size;
    view = merkV; session = merkSess; render();
    return gefuellt > 0 || 'der Zwischenspeicher blieb leer';
  });

  // ================================================ Abgleich zwischen zwei Geraeten (v45)
  /* \U0001f534 Karls Meldung: "habe eine Trainingseinheit auf dem Handy eingetragen, den Erfolg
     fuer den Tag bekommen -- auf dem PC aber nicht, obwohl mir das Training dort angezeigt
     wird." Zusammengefuehrt wurden nur Einheiten und Gewichte; alles andere im Profil kam
     unveraendert von `basis`, und `basis` ist praktisch immer das eigene Geraet. */
  const heute = heuteKey();
  const blobMit = (p) => ({ programs:[], sessions:[], profile:Object.assign({xp:0}, p), settings:{} });

  t('Der Haken vom anderen Geraet kommt an', () => {
    const r = blobsZusammen(
      blobMit({ aufgaben:{ tag:heute, fertig:{ auf:true } } }),
      blobMit({ aufgaben:{ tag:heute, fertig:{ auf:true, train:true } } }));
    return r.blob.profile.aufgaben.fertig.train === true || 'Trainiert fehlt weiterhin';
  });
  // \u26a0\ufe0f Und die XP dazu, exakt aus dem Katalog - nicht geschaetzt.
  t('Die XP der uebernommenen Aufgabe kommen mit', () => {
    const wert = AUFGABEN.find(a=>a.id==='train').xp;
    const r = blobsZusammen(
      blobMit({ xp:100, aufgaben:{ tag:heute, fertig:{ auf:true } } }),
      blobMit({ xp:999, aufgaben:{ tag:heute, fertig:{ auf:true, train:true } } }));
    return r.blob.profile.xp === 100 + wert || 'xp=' + r.blob.profile.xp + ', erwartet ' + (100+wert);
  });
  t('Eine Aufgabe, die beide kennen, wird nicht doppelt bezahlt', () => {
    const r = blobsZusammen(
      blobMit({ xp:100, aufgaben:{ tag:heute, fertig:{ train:true } } }),
      blobMit({ xp:100, aufgaben:{ tag:heute, fertig:{ train:true } } }));
    return r.blob.profile.xp === 100 || 'xp=' + r.blob.profile.xp;
  });
  t('Ein aelterer Tag von drueben ueberschreibt den heutigen nicht', () => {
    const r = blobsZusammen(
      blobMit({ aufgaben:{ tag:heute, fertig:{ auf:true } } }),
      blobMit({ aufgaben:{ tag:'2020-01-01', fertig:{ auf:true, train:true } } }));
    return (r.blob.profile.aufgaben.tag === heute && !r.blob.profile.aufgaben.fertig.train)
      || JSON.stringify(r.blob.profile.aufgaben);
  });
  /* \U0001f534 Der schwerere Fall als der fehlende Haken: kennt das zweite Geraet die Auszahlung
     nicht, zahlt es denselben Erfolg NOCHMAL aus. */
  t('Ausgezahlte Erfolge kommen mit', () => {
    const r = blobsZusammen(blobMit({ erfolge:{} }), blobMit({ erfolge:{ e1:true } }));
    return r.blob.profile.erfolge.e1 === true || 'der Erfolg fehlt weiterhin';
  });
  t('Und ihre XP genau einmal', () => {
    const wert = ERFOLGE.find(e=>e.id==='e1').xp;
    const r = blobsZusammen(blobMit({ xp:500, erfolge:{} }), blobMit({ xp:9, erfolge:{ e1:true } }));
    return r.blob.profile.xp === 500 + wert || 'xp=' + r.blob.profile.xp;
  });
  t('Ein beiden bekannter Erfolg bringt nichts dazu', () => {
    const r = blobsZusammen(blobMit({ xp:500, erfolge:{ e1:true } }), blobMit({ xp:500, erfolge:{ e1:true } }));
    return r.blob.profile.xp === 500 || 'xp=' + r.blob.profile.xp;
  });
  /* \U0001f534 Mahlzeiten sind echter Inhalt, kein Zustand. Wer am Handy eintraegt und danach
     den PC aufmacht, hat sie bisher verloren, sobald der PC geschoben hat. */
  t('Mahlzeiten vom anderen Geraet gehen nicht verloren', () => {
    const r = blobsZusammen(
      blobMit({ kcal:{ foods:[], meals:[{id:'a', date:Date.now(), kcal:500}] } }),
      blobMit({ kcal:{ foods:[], meals:[{id:'b', date:Date.now(), kcal:700}] } }));
    const ids = r.blob.profile.kcal.meals.map(m=>m.id).sort().join(',');
    return ids === 'a,b' || 'uebrig: ' + ids;
  });
  t('Eigene Lebensmittel auch nicht', () => {
    const r = blobsZusammen(
      blobMit({ kcal:{ foods:[{id:'f1', name:'Quark'}], meals:[] } }),
      blobMit({ kcal:{ foods:[{id:'f2', name:'Skyr'}],  meals:[] } }));
    return r.blob.profile.kcal.foods.length === 2 || 'nur ' + r.blob.profile.kcal.foods.length;
  });
  /* ---- Der Favoriten-Stern ueber zwei Geraete (03.09.2026, aus dem Agentenlauf) ----
     🔴 Der Fund war: `vereinige()` ueberspringt bekannte Kennungen GANZ. Ein Stern an einem
     Lebensmittel, das beide Geraete kennen, waere nie herübergekommen -- und es gab keine
     einzige Pruefung, die dasselbe Lebensmittel mit verschiedenen Feldern durch den
     Abgleich schickt. Die Pruefung darueber benutzt zwei verschiedene Kennungen (f1/f2)
     und kann den Fall deshalb nicht sehen. */
  t('Ein Stern kommt auf das zweite Geraet', () => {
    const alt = Date.now() - 60000, neu = Date.now();
    const r = blobsZusammen(
      blobMit({ kcal:{ foods:[{id:'f1', name:'Quark', fav:false, favAb:alt}], meals:[] } }),
      blobMit({ kcal:{ foods:[{id:'f1', name:'Quark', fav:true,  favAb:neu}], meals:[] } }));
    const f = r.blob.profile.kcal.foods.find(x=>x.id==='f1');
    if(!f) return 'das Lebensmittel ist ganz verschwunden';
    return f.fav === true || 'der Stern kam nicht mit';
  });
  /* 🔴 Die Gegenrichtung, und die ist der eigentliche Grund fuer den Zeitstempel: „Stern
     gewinnt immer" waere die naheliegende Loesung und falsch -- dann kaeme ein weggeklickter
     Favorit vom zweiten Geraet ewig zurueck. */
  t('Ein weggeklickter Stern bleibt weg', () => {
    const alt = Date.now() - 60000, neu = Date.now();
    const r = blobsZusammen(
      blobMit({ kcal:{ foods:[{id:'f1', name:'Quark', fav:false, favAb:neu}], meals:[] } }),
      blobMit({ kcal:{ foods:[{id:'f1', name:'Quark', fav:true,  favAb:alt}], meals:[] } }));
    const f = r.blob.profile.kcal.foods.find(x=>x.id==='f1');
    return f.fav === false || 'der alte Stern ist zurueckgekommen';
  });
  t('Ein Lebensmittel ohne Zeitstempel wird nicht zur juengeren Angabe', () => {
    /* Eintraege von vor dieser Fassung haben kein `favAb` -- die duerfen einen echten,
       spaeter gesetzten Stern nicht ueberstimmen. */
    const r = blobsZusammen(
      blobMit({ kcal:{ foods:[{id:'f1', name:'Quark', fav:true, favAb:Date.now()}], meals:[] } }),
      blobMit({ kcal:{ foods:[{id:'f1', name:'Quark'}], meals:[] } }));
    const f = r.blob.profile.kcal.foods.find(x=>x.id==='f1');
    return f.fav === true || 'ein Eintrag ohne Zeitstempel hat den Stern geloescht';
  });
  /* ---- Alte Aufgaben-Kennung aus einem frueheren Katalog ---- */
  t('Die abgeschaffte Aufgabe ein zaehlt weiter ihre 10 XP', () => {
    const heute = (() => { const d=new Date();
      return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'); })();
    const b = blobMit({ xp:0, aufgaben:{ tag:heute, fertig:{} } });
    const d = blobMit({ xp:0, aufgaben:{ tag:heute, fertig:{ ein:true } } });
    const r = blobsZusammen(b, d);
    /* Der Haken kommt herueber -- und mit ihm die 10 XP von damals. Ohne den Eintrag in
       ALTE_AUFGABEN waere der Haken da und die Punkte still weg. */
    return r.blob.profile.xp === 10 || 'xp=' + r.blob.profile.xp + ' statt 10';
  });
  /* ➡️ v0.129 (30.11.2026): Dasselbe fuer „Mahlzeit". Ein Geraet mit der alten Fassung kann
     heute noch eine Mahlzeit abhaken -- beim Abgleich muessen die 10 XP mitkommen. */
  t('Die abgeschaffte Aufgabe mahlzeit zaehlt weiter ihre 10 XP', () => {
    const heute = (() => { const d=new Date();
      return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'); })();
    const b = blobMit({ xp:0, aufgaben:{ tag:heute, fertig:{} } });
    const d = blobMit({ xp:0, aufgaben:{ tag:heute, fertig:{ mahlzeit:true } } });
    const r = blobsZusammen(b, d);
    return r.blob.profile.xp === 10 || 'xp=' + r.blob.profile.xp + ' statt 10';
  });
  t('Dieselbe Mahlzeit kommt nicht zweimal', () => {
    const m = {id:'a', date:Date.now(), kcal:500};
    const r = blobsZusammen(blobMit({ kcal:{foods:[], meals:[m]} }), blobMit({ kcal:{foods:[], meals:[m]} }));
    return r.blob.profile.kcal.meals.length === 1 || 'zweimal drin';
  });
  // Ein Schritt-Eintrag je Tag, der spaetere gewinnt - dieselbe Regel wie beim Gewicht.
  t('Schritte: ein Eintrag je Tag, der spaetere gewinnt', () => {
    /* 🔴 Hier stand bis zum 13.09.2026 `const n = Date.now()` -- und der fruehere Eintrag
       eine Stunde davor. **Zwischen 00:00 und 01:00 liegt „eine Stunde davor" auf GESTERN**,
       dann sind es zwei Tage und die Pruefung ist rot, obwohl nichts kaputt ist. Aufgefallen
       beim ersten Prueflauf nach Mitternacht, um 00:28. Tagsueber war sie immer gruen -- eine
       Pruefung, die von der Uhrzeit abhaengt, prueft auch die Uhrzeit.
       ➡️ Fest auf heute 12:00: beide Zeitpunkte liegen sicher im selben Kalendertag. */
    const mittag = new Date(); mittag.setHours(12, 0, 0, 0);
    const n = mittag.getTime();
    const r = blobsZusammen(
      blobMit({ kcal:{foods:[], meals:[], steps:[{date:n-3600000, n:4000}]} }),
      blobMit({ kcal:{foods:[], meals:[], steps:[{date:n, n:9000}]} }));
    const st = r.blob.profile.kcal.steps;
    return (st.length === 1 && st[0].n === 9000) || JSON.stringify(st);
  });
  // \u26a0\ufe0f Sonst kaeme das Wiederkommen, obwohl man auf dem anderen Geraet taeglich da war.
  t('Zuletzt-da nimmt den spaeteren Zeitpunkt', () => {
    const n = Date.now();
    const r = blobsZusammen(blobMit({ zuletztDa: n-20*864e5 }), blobMit({ zuletztDa: n }));
    return r.blob.profile.zuletztDa === n || 'es blieb beim alten Zeitpunkt';
  });
  // \U0001f534 Der Einbau: uebernommen muss auch das Neue mitzaehlen, sonst wird nicht
  // zurueckgeschoben und das andere Geraet erfaehrt nie davon.
  t('Neues aus dem Essen zaehlt als uebernommen', () => {
    const r = blobsZusammen(
      blobMit({ kcal:{foods:[], meals:[]} }),
      blobMit({ kcal:{foods:[], meals:[{id:'b', date:Date.now(), kcal:700}]} }));
    return r.uebernommen >= 1 || 'uebernommen=' + r.uebernommen;
  });

  // ================================================ Admin und Seitenwechsel (v45)
  /* \U0001f534 Karl: "meine Admin-Konsole auf dem Handy ist ausserdem weg." Die Geste hat auch
     wieder ZUGESPERRT -- fuenfmal auf Brock getippt, waehrend sie offen war, und der Hinweis
     dazu ist nach 1,8 Sekunden verschwunden. */
  /* ⚠️ Verhalten pruefen, nicht Quelltext: die erste Fassung suchte nach
     `devAdmin=!devAdmin` und fand es im KOMMENTAR, der die alte Fassung erklaert. */
  const brockTippen = (mal) => {
    const b = document.querySelector('#app .mascot'); if(!b) return null;
    for(let i=0;i<mal;i++) b.click();
    return devAdmin;
  };
  t('Fuenfmal tippen schliesst auf', () => {
    const mV=view, mD=devAdmin, mS=session;
    if(!session) session={access_token:'t'};
    devAdmin=false; DB.set('devadmin',false);
    /* 11.09.2026: Brock ist mit dem Trainings-Teil auf den zweiten Reiter gezogen, und die
       Geste mit ihm. Auf "Home" gibt es ihn nicht mehr -- dort waere das eine Geste auf
       einer Figur, die gar nicht dasteht. */
    view='training'; render();
    const r = brockTippen(5);
    view=mV; devAdmin=mD; DB.set('devadmin',mD); session=mS; render();
    return r === true || (r === null ? 'kein Brock auf dem Trainings-Reiter' : 'blieb zu');
  });
  t('Nochmal tippen sperrt nicht wieder zu', () => {
    const mV=view, mD=devAdmin, mS=session;
    if(!session) session={access_token:'t'};
    devAdmin=true; DB.set('devadmin',true);
    view='training'; render();
    const r = brockTippen(5);
    view=mV; devAdmin=mD; DB.set('devadmin',mD); session=mS; render();
    return r === true || (r === null ? 'kein Brock auf dem Trainings-Reiter' : 'die Geste hat zugesperrt');
  });
  t('Zumachen geht nur noch bewusst', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return q.indexOf('data-admin="zu"') > -1 || 'es gibt keinen Knopf zum Zumachen';
  });
  t('Die goldene Nachricht ist raus', () => {
    const mV = view; view = 'erfolge'; renderErfolge();
    const txt = document.getElementById('app').textContent;
    view = mV;
    return txt.indexOf('neu freigeschaltet') === -1 || 'der Kasten steht noch da';
  });
  // \u26a0\ufe0f Die NEU-Markierung selbst bleibt - gestrichen war der Kasten, nicht der Hinweis.
  t('Die NEU-Markierung am Erfolg bleibt', () => {
    const mS = sessions, mG = profile.erfolgeGesehen, mV = view;
    sessions = []; profile.erfolgeGesehen = null; erfolgeGesehenInit();
    sessions = [{ id:'a1', date:Date.now(), entries:[], xp:0, pr:0 }];
    view = 'erfolge'; renderErfolge();
    const n = document.querySelectorAll('#app .erf-frisch').length;
    view = mV; profile.erfolgeGesehen = mG; sessions = mS;
    return n >= 1 || 'nichts mehr golden markiert';
  });
  /* Der Seitenwechsel: geprueft wird, dass die Bewegung ueberhaupt gesetzt wird und in
     welche Richtung -- ein echter Wisch laesst sich headless nicht nachstellen. */
  t('Nach rechts wechseln kommt von rechts herein', () => {
    const mV = view, mS = session;
    if(!session) session = { access_token:'t' };
    view = 'home'; reiterZeigen('training');
    const kl = document.getElementById('app').className;
    view = mV; session = mS; render();
    return /rein-r/.test(kl) || 'Klassen: ' + kl;
  });
  /* ✅ 11.09.2026: hier stand `view = 'settings'`. Seit `settings` kein Reiter mehr ist,
     findet `reiterZeigen()` dafuer keinen Platz in `REITER` (indexOf === -1) und animiert
     bewusst gar nicht -- richtig so, aber als Ausgangspunkt fuer diese Pruefung taugt es
     nicht mehr. `profil` steht an derselben Stelle der Leiste und ist hinter `home`. */
  t('Zurueck kommt von links herein', () => {
    const mV = view, mS = session;
    if(!session) session = { access_token:'t' };
    view = 'profil'; reiterZeigen('home');
    const kl = document.getElementById('app').className;
    view = mV; session = mS; render();
    return /rein-l/.test(kl) || 'Klassen: ' + kl;
  });
  // \u26a0\ufe0f Derselbe Reiter darf nicht animieren - sonst zuckt es bei jedem Tipp auf den,
  // auf dem man schon steht.
  t('Derselbe Reiter zuckt nicht', () => {
    const mV = view, mS = session;
    if(!session) session = { access_token:'t' };
    view = 'home'; reiterZeigen('home');
    const kl = document.getElementById('app').className;
    view = mV; session = mS; render();
    return !/rein-/.test(kl) || 'Klassen: ' + kl;
  });

  t('Ohne offenen Dialog tut das Aufloesen nichts', () => {
    keyDialogAufloesen(); keyDialogAufloesen();   // darf nicht werfen
    return true;
  });

  // ================================================ Aus dem Durchsehen, 2. Runde (v43)
  /* 🔴 Abmelden und Loeschen haben Plaene, Einheiten und Profil zurueckgesetzt -- die
     kontogebundenen Sachen daneben aber nicht. Der schaerfste Fall: eine abgeschickte, noch
     nicht zugestellte Meldung haengt an der Verbindung, nicht am Konto. Die naechste
     Anmeldung haette sie mit IHREM Token rausgeschickt. */
  const raeumProbe = (auchSchluessel) => {
    localStorage.setItem(MELD_KEY, JSON.stringify([{id:'m1', text:'offen', umfeld:{}}]));
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'p1', antwort:'Hi', gelesen_am:null}]));
    DB.set('postfach-gelesen', ['p9']);
    DB.set('aikey', 'AIzaTEST');
    kontoDatenRaeumen(auchSchluessel);
    return { meld: (localStorage.getItem(MELD_KEY)||'').length,
             post: (localStorage.getItem(POST_KEY)||'').length,
             gel:  (DB.get('postfach-gelesen', []) || []).length,
             key:  DB.get('aikey','') };
  };
  t('Abmelden nimmt offene Meldungen mit', () => {
    const r = raeumProbe(false); DB.set('aikey','');
    return r.meld === 0 || 'es liegt noch etwas im Ausgang';
  });
  t('Abmelden raeumt das Postfach', () => {
    const r = raeumProbe(false); DB.set('aikey','');
    return (r.post === 0 && r.gel === 0) || 'post=' + r.post + ' gelesen=' + r.gel;
  });
  /* ⚠️ Der Schluessel gehoert zum GERAET, nicht zum Konto -- steht so in den
     Einstellungen. Ihn beim Abmelden wegzunehmen waere eine Schikane. */
  t('Abmelden laesst den KI-Schluessel liegen', () => {
    const r = raeumProbe(false); DB.set('aikey','');
    return r.key === 'AIzaTEST' || 'der Schluessel ist weg: ' + JSON.stringify(r.key);
  });
  // ⚠️ Beim Loeschen steht "alle Daten dauerhaft" -- dann darf nichts uebrigbleiben.
  t('Konto loeschen nimmt auch den Schluessel mit', () => {
    const r = raeumProbe(true); DB.set('aikey','');
    return r.key === '' || 'der Schluessel liegt noch da';
  });
  /* 🔴 Und wieder der Einbau statt nur des Teils. Ueber APP_QUELLE, sonst faende die
     Pruefung ihren eigenen Text im Dokument wieder. */
  t('Abmelden ruft das Aufraeumen auch auf', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return q.indexOf('kontoDatenRaeumen(false)') > -1 || 'authSignOut raeumt nicht auf';
  });
  t('Konto loeschen ruft es mit dem Schluessel auf', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return q.indexOf('kontoDatenRaeumen(true)') > -1 || 'deleteAccount raeumt den Schluessel nicht mit';
  });
  /* 🔴 Der vierte Posten, der beim Abmelden liegenblieb (30.08.2026) -- und der einzige, den
     `kontoDatenRaeumen()` gar nicht erreichen kann: die Push-Anmeldung liegt nicht im
     Browser-Speicher, sondern im Geraet und in `gym_push`. Folge 1: das Handy brummte
     weiter fuer ein Konto, das hier niemand mehr hat. Folge 2, die schlimmere: `subscribe()`
     gibt bei gleichem Schluessel DIESELBE endpoint zurueck -- der Primaerschluessel von
     `gym_push`. Das Anlegen des Naechsten wurde damit ein Aendern an einer fremden Zeile,
     was die Zeilensperre verbietet. Er sah „spaeter nochmal", und spaeter ging es genauso
     wenig.
     ⚠️ Der Service Worker laeuft in den Pruefungen nie (siehe Merkposten oben), also ist
     hier nur der Quelltext nachzulesen. Das ist Lesen, kein Ausfuehren -- und genau deshalb
     wird die REIHENFOLGE mitgeprueft: sie ist der Teil, den ein Blick uebersieht. */
  /* ⚠️ Kommentare RAUS, bevor gesucht wird. Sonst prueft die Reihenfolge sich an dem Text,
     der die Reihenfolge erklaert: in `authSignOut` steht „vor `clearSession()`" als Hinweis
     ueber dem Aufruf -- und der Hinweis stuende vor `pushAbmelden()`, der echte Aufruf
     dahinter. Die Pruefung waere gruen geworden, waere der Aufruf ganz unten gelandet. */
  const rumpf = (q, name) => { const a = q.indexOf('function ' + name);
    if (a < 0) return ''; const b = q.indexOf('\nasync function ', a + 10);
    return q.slice(a, b < 0 ? a + 3000 : b)
            .replace(/\/\*[\s\S]*?\*\//g, '').replace(/^[ \t]*\/\/.*$/gm, ''); };
  t('Abmelden loest auch die Push-Anmeldung auf', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return rumpf(q, 'authSignOut').indexOf('pushAbmelden()') > -1
      || 'authSignOut meldet Push nicht ab';
  });
  t('Push wird abgemeldet, SOLANGE das Token noch gilt', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const r = rumpf(q, 'authSignOut');
    const p = r.indexOf('pushAbmelden()'), c = r.indexOf('clearSession()');
    if (p < 0 || c < 0) return 'einer der beiden Aufrufe fehlt';
    // Danach ist das Token weg und das DELETE auf gym_push kaeme nie durch.
    return p < c || 'pushAbmelden() steht hinter clearSession()';
  });
  t('Konto loeschen meldet Push mit ab', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return rumpf(q, 'deleteAccount').indexOf('pushAbmelden()') > -1
      || 'deleteAccount laesst die Push-Anmeldung stehen';
  });
  t('Push abmelden loest erst im Geraet, dann auf dem Server', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const r = rumpf(q, 'pushAbmelden');
    const u = r.indexOf('.unsubscribe()'), d = r.indexOf('method:\'DELETE\'');
    if (u < 0 || d < 0) return 'einer der beiden Schritte fehlt';
    /* Andersherum bliebe bei einem Netzfehler eine Anmeldung im Geraet ohne Zeile auf
       dem Server: der Schalter stuende auf „an" und es kaeme nie etwas. */
    return u < d || 'der Server wird vor dem Geraet geraeumt';
  });
  t('Nach dem Abmelden steht keine rote Zahl mehr', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'p1', antwort:'Hi', gelesen_am:null}]));
    const vorher = postfachUngelesen();
    kontoDatenRaeumen(false);
    const nachher = postfachUngelesen();
    return (vorher === 1 && nachher === 0) || 'vorher=' + vorher + ' nachher=' + nachher;
  });

  // ================================================ Aus dem Durchsehen (v42)
  /* 🔴 Der Fund, der beim Durchsehen am peinlichsten war: das Wiederkommen stand ganz
     am Ende der Startfolge und ueberschrieb damit jede Ansicht, die vorher gesetzt worden war
     -- eine offene Einheit, den Assistenten, die Schritte aus dem Link. Eine Stunde nach dem
     Einbauen gefunden, und zwar nur durch Lesen. */
  t('Eine offene Einheit hat Vorrang vor dem Wiederkommen', () =>
    eq(startAnsicht('workout', true, {id:'x'}), 'workout'));
  t('Auch eine gesetzte Ansicht schlaegt das Wiederkommen', () => {
    const fehl = ['body','onboard','plans'].filter(v => startAnsicht(v, true, null) !== v);
    return fehl.length === 0 || 'ueberschrieben: ' + fehl.join(', ');
  });
  t('Steht sonst nichts an, kommt das Wiederkommen', () =>
    eq(startAnsicht('home', true, null), 'comeback'));
  t('Ohne Faelligkeit bleibt die Startseite stehen', () =>
    eq(startAnsicht('home', false, null), 'home'));
  // ⚠️ Auch auf der Startseite nicht, solange eine Einheit laeuft.
  t('Bei laufender Einheit kommt es auch von der Startseite nicht', () =>
    eq(startAnsicht('home', true, {id:'x'}), 'home'));
  /* 🔴 Und der Einbau, nicht nur das Teil: die Startfolge muss die Funktion auch
     BENUTZEN. Geprueft ueber APP_QUELLE -- den Quelltext der App ohne diese Pruefungen.
     Ein Blick in `document.documentElement.innerHTML` faende hier sich selbst wieder. */
  t('Die Startfolge benutzt die Entscheidung auch', () => {
    const q = window.APP_QUELLE || '';
    if(!q) return 'APP_QUELLE fehlt';
    return q.indexOf('view = startAnsicht(view, comebackPruefen(), active);') > -1
      || 'die Startfolge entscheidet an der Funktion vorbei';
  });

  // ================================================ Aus dem Durchsehen (v42)
  /* 🔴 sw.js laeuft in dieser Seite NIE -- ein Service Worker hat eine eigene Umgebung.
     Sein Quelltext wird als Zeichenkette hereingereicht (SW_QUELLE), also wird hier GELESEN,
     nicht ausgefuehrt. Fuer diesen Fund reicht das: die Frage ist, ob der Riegel dasteht. */
  t('Der Service Worker faengt nur die eigene Seite ab', () => {
    const q = window.SW_QUELLE || '';
    if(!q) return 'SW_QUELLE fehlt';
    return /u\.origin\s*!==\s*self\.location\.origin/.test(q)
      || 'kein Riegel gegen fremde Adressen im fetch-Handler';
  });
  t('Der Riegel steht VOR dem respondWith', () => {
    const q = window.SW_QUELLE || '';
    const riegel = q.indexOf('u.origin !== self.location.origin');
    const antwort = q.indexOf('e.respondWith');
    return (riegel > -1 && antwort > -1 && riegel < antwort)
      || 'Riegel=' + riegel + ' respondWith=' + antwort;
  });

  /* 🔴 Zwei gleichzeitige Aufrufe duerfen den refresh_token nicht doppelt verbrauchen.
     Supabase gibt bei jedem Auffrischen einen neuen aus; der zweite Aufruf bekaeme 400, und
     der 4xx-Zweig wirft die Anmeldung weg. Beim Start laufen cloudSyncStart() und
     postfachAuffrischen() nebeneinander -- genau dieser Fall. */
  await tA('Zwei gleichzeitige Aufrufe frischen nur einmal auf', async () => {
    const mF = window.fetch, mS = session;
    let rufe = 0;
    session = { access_token:'alt', refresh_token:'r1', expires_at: Date.now() - 1000,
                username:'k', user:{ id:'u1', email:'a@b.de' } };
    window.fetch = async () => { rufe++;
      await new Promise(r => setTimeout(r, 20));
      return { ok:true, status:200, json: async () => ({ access_token:'neu', refresh_token:'r2',
               expires_in:3600, user:{ id:'u1', email:'a@b.de' } }) }; };
    const [a, b] = await Promise.all([ensureToken(), ensureToken()]);
    window.fetch = mF; session = mS;
    return (rufe === 1 && a === true && b === true) || 'Aufrufe=' + rufe + ' a=' + a + ' b=' + b;
  });
  // ⚠️ Der Riegel muss nach einem Fehlschlag wieder aufgehen - sonst wartet der
  // naechste Aufruf ewig auf ein Versprechen, das laengst beantwortet ist.
  await tA('Nach einem Fehlschlag geht es beim naechsten Mal wieder', async () => {
    const mF = window.fetch, mS = session;
    let rufe = 0;
    session = { access_token:'alt', refresh_token:'r1', expires_at: Date.now() - 1000,
                username:'k', user:{ id:'u1', email:'a@b.de' } };
    window.fetch = async () => { rufe++; throw new Error('kein Netz'); };
    const erst = await ensureToken();
    const zweit = await ensureToken();
    window.fetch = mF; session = mS;
    return (rufe === 2 && erst === false && zweit === false)
      || 'Aufrufe=' + rufe + ' erst=' + erst + ' zweit=' + zweit;
  });

  // ================================================ Wiederkommen (v41)
  /* \U0001f534 Karls Nachsatz war die eigentliche Anforderung: "natuerlich nicht direkt, wenn
     man die Website das erste Mal oeffnet -- wirklich nur nach 2 Wochen." Ein "schoen, dass
     du wieder da bist" beim allerersten Oeffnen waere peinlich. */
  const cbSichern = () => ({ z: profile.zuletztDa, s: sessions, o: profile.onboarded, v: view });
  const cbZurueck = (m) => { profile.zuletztDa = m.z; sessions = m.s; profile.onboarded = m.o; view = m.v; };
  const cbEinheit = () => [{ id:'x', date: Date.now()-30*864e5, entries:[], xp:0, pr:0 }];

  t('Beim allerersten Oeffnen kommt es NICHT', () => {
    const m = cbSichern();
    profile.zuletztDa = null; sessions = cbEinheit(); profile.onboarded = true;
    const r = comebackFaellig();
    cbZurueck(m);
    return r === false || 'es kaeme beim ersten Oeffnen';
  });
  t('Nach zwei Wochen Pause kommt es', () => {
    const m = cbSichern();
    profile.zuletztDa = Date.now() - 15*864e5; sessions = cbEinheit(); profile.onboarded = true;
    const r = comebackFaellig();
    cbZurueck(m);
    return r === true || 'es kaeme nach 15 Tagen nicht';
  });
  t('Nach dreizehn Tagen noch nicht', () => {
    const m = cbSichern();
    profile.zuletztDa = Date.now() - 13*864e5; sessions = cbEinheit(); profile.onboarded = true;
    const r = comebackFaellig();
    cbZurueck(m);
    return r === false || 'es kaeme schon nach 13 Tagen';
  });
  // \u26a0\ufe0f Wer nie angefangen hat, war nicht weg.
  t('Ohne Einheiten und ohne Einrichtung kommt es nicht', () => {
    const m = cbSichern();
    profile.zuletztDa = Date.now() - 40*864e5; sessions = []; profile.onboarded = false;
    const r = comebackFaellig();
    cbZurueck(m);
    return r === false || 'es kaeme fuer jemanden, der nie da war';
  });
  /* \U0001f534 Reihenfolge: erst fragen, dann stempeln. Andersherum waere die Antwort immer
     "nein", und das Wiederkommen kaeme nie -- ein Fehler, den keine Einzelpruefung der beiden
     Haelften sehen wuerde. */
  t('Gefragt wird vor dem Stempeln', () => {
    const m = cbSichern();
    profile.zuletztDa = Date.now() - 20*864e5; sessions = cbEinheit(); profile.onboarded = true;
    const faellig = comebackPruefen();
    const neuerStempel = profile.zuletztDa;
    cbZurueck(m);
    return (faellig === true && Date.now() - neuerStempel < 5000)
      || 'faellig=' + faellig + ' Stempel gesetzt=' + (Date.now() - neuerStempel < 5000);
  });
  t('Beim zweiten Mal am selben Tag kommt es nicht nochmal', () => {
    const m = cbSichern();
    profile.zuletztDa = Date.now() - 20*864e5; sessions = cbEinheit(); profile.onboarded = true;
    comebackPruefen();
    const nochmal = comebackPruefen();
    cbZurueck(m);
    return nochmal === false || 'es kaeme direkt nochmal';
  });
  t('Die Ansicht nennt Rang, Level und die Einheiten', () => {
    const m = cbSichern();
    sessions = cbEinheit(); comebackTage = 21;
    view = 'comeback'; renderComeback();
    const txt = document.getElementById('app').textContent;
    cbZurueck(m);
    const fehlt = ['Dein Rang', 'Level', 'Einheiten bisher'].filter(x => txt.indexOf(x) === -1);
    return fehlt.length === 0 || 'fehlt: ' + fehlt.join(', ');
  });
  // 01.12.2026 (v0.140): \u201eDie Ansicht sagt, dass nichts verfallen ist" ist raus -- der Satz selbst
  // ist raus (Karl: \u201eDeine ganzen kleinen Texte sollen weg", ganze App).
  t('Aus der Ansicht kommt man wieder heraus', () => {
    const m = cbSichern();
    sessions = cbEinheit(); comebackTage = 21;
    view = 'comeback'; renderComeback();
    const raus = document.querySelectorAll('#app [data-act^="cb:"]').length;
    cbZurueck(m);
    return raus >= 1 || 'kein Weg aus der Ansicht heraus';
  });

  // ================================================ Admin: Tutorials (v41)
  t('Beide Tutorials stehen in der Admin-Konsole', () => {
    const mV = view, mD = devAdmin;
    devAdmin = true; view = 'admin'; renderAdmin();
    const q = document.getElementById('app').innerHTML;
    view = mV; devAdmin = mD;
    // Seit v0.133 zwei: Trainingsplan und Wiederkommen (das Ernaehrungs-Tutorial ist mit dem Essen raus).
    const fehlt = ['tut:plan', 'tut:comeback'].filter(x => q.indexOf(x) === -1);
    return fehlt.length === 0 || 'fehlt in der Konsole: ' + fehlt.join(', ');
  });
  /* \u26a0\ufe0f Das Abspielen darf nichts anfassen. Wer sich das Wiederkommen ansieht, will es
     sehen -- nicht seinen Zeitstempel verlieren und es danach echt bekommen. */
  t('Das Abspielen ruehrt die Daten nicht an', () => {
    const mV = view, mD = devAdmin, mZ = profile.zuletztDa, mX = profile.xp;
    devAdmin = true; profile.zuletztDa = 12345;
    view = 'admin'; renderAdmin();
    document.querySelector('[data-admin="tut:comeback"]').click();
    const wo = view, zeit = profile.zuletztDa, xp = profile.xp;
    view = mV; devAdmin = mD; profile.zuletztDa = mZ; profile.xp = mX; render();
    return (wo === 'comeback' && zeit === 12345 && xp === mX)
      || 'view=' + wo + ' zuletztDa=' + zeit;
  });

  // ================================================ Wischen zwischen den Reitern (v41)
  /* Geprueft wird die ENTSCHEIDUNG, nicht der Finger: welche vier Reiter, in welcher
     Reihenfolge, und wo nicht gewischt wird. Ein echter Wisch laesst sich hier nicht
     nachstellen -- headless kennt keine Beruehrung. */
  t('Die Reiter stehen in der Reihenfolge der Leiste', () => {
    const inLeiste = [...document.querySelectorAll('#nav button')].map(b => b.dataset.nav);
    return JSON.stringify(REITER) === JSON.stringify(inLeiste)
      || 'Reiter ' + JSON.stringify(REITER) + ' gegen Leiste ' + JSON.stringify(inLeiste);
  });
  // \U0001f534 Der wichtigste Riegel: aus einer laufenden Einheit darf kein Wisch herausfuehren.
  t('Aus einer laufenden Einheit wird nicht gewischt', () => {
    return REITER.indexOf('workout') === -1 || 'die Einheit steht in der Wisch-Liste';
  });
  t('Auch Assistent und Wiederkommen sind ausgenommen', () => {
    const drin = ['onboard', 'comeback', 'meldung', 'privacy'].filter(v => REITER.indexOf(v) !== -1);
    return drin.length === 0 || 'wischbar, obwohl es nicht sollte: ' + drin.join(', ');
  });

  // ================================================ Leiste + Konto-Karte (v40)
  /* 🔴 Am 27.08.2026 stand hier ein paar Stunden eine Korrektur, die die untere Leiste
     an den sichtbaren Bildschirm heften sollte. Karls Meldung danach: die Leiste war gar nicht
     mehr zu sehen und wanderte beim Ueberziehen bis zur Bildschirmmitte. Zurueckgebaut.
     Diese Pruefung haelt fest, dass niemand die Leiste mehr von Hand verschiebt -- der
     Browser macht `position:fixed; bottom:0` selbst richtig. */
  /* ⚠️ Diese Pruefung sah zuerst im Quelltext der Seite nach - und fand dort ihren
     EIGENEN Text wieder, weil die Pruefungen mit im Dokument stehen. Sie war rot, obwohl
     nichts kaputt war. Jetzt wird das VERHALTEN geprueft: die Leiste darf sich auch dann
     nicht bewegen, wenn der sichtbare Bildschirm sich meldet. */
  t('Die untere Leiste wird nicht von Hand verschoben', () => {
    const nav = document.getElementById('nav');
    if (/transform/.test(nav.getAttribute('style') || ''))
      return 'die Leiste traegt ein transform: ' + nav.getAttribute('style');
    if (window.visualViewport) {
      window.visualViewport.dispatchEvent(new Event('resize'));
      window.visualViewport.dispatchEvent(new Event('scroll'));
    }
    window.dispatchEvent(new Event('orientationchange'));
    const t2 = getComputedStyle(nav).transform;
    return (t2 === 'none' || t2 === '') || 'nach einem Viewport-Ereignis steht dort: ' + t2;
  });
  /* ✅ 11.09.2026 umgedreht, nicht geloescht. Karls Ansage: die Leiste soll "rund und
     schweben" -- sie klebt also NICHT mehr unten an.
     🔴 Was diese Pruefung eigentlich schuetzt, bleibt unveraendert und ist der wichtigere
     Teil: `position:fixed`. Die Leiste darf nicht mit dem Inhalt wegscrollen. Genau das
     stand hier von Anfang an im Namen ("nicht am Inhalt"), und genau das wird weiter
     verlangt. Dazu kommt neu: sie muss wirklich Abstand halten, sonst waere aus dem
     Schweben stillschweigend wieder ein Ankleben geworden. */
  t('Die Leiste scrollt nicht mit und klebt nicht unten an', () => {
    const st = getComputedStyle(document.getElementById('nav'));
    if (st.position !== 'fixed') return 'position=' + st.position;
    return (st.bottom !== '0px' && parseFloat(st.bottom) > 0)
      || 'die Leiste klebt wieder unten an: bottom=' + st.bottom;
  });
  /* Karls Ansage: der Zuruecksetzen-Knopf gehoert zwischen Abmelden und Konto loeschen.
     ⚠️ Sachlich sind die drei eine Leiter: abmelden (nichts weg), zuruecksetzen (Daten
     weg, Konto bleibt), Konto loeschen (alles weg). */
  t('Zuruecksetzen steht zwischen Abmelden und Konto loeschen', () => {
    const mV = view, mS = session, mA = devAdmin;
    if(!session) session = { access_token:'t', user:{email:'a@b.de'}, username:'k' };
    devAdmin = false;
    view = 'settings'; renderSettings();
    const q = document.getElementById('app').innerHTML;
    const ab = q.indexOf('data-act="logout"');
    const re = q.indexOf('data-act="resetall"');
    const de = q.indexOf('data-act="delaccount"');
    view = mV; session = mS; devAdmin = mA;
    if (ab < 0 || re < 0 || de < 0) return 'ein Knopf fehlt: ab=' + ab + ' re=' + re + ' de=' + de;
    return (ab < re && re < de) || 'Reihenfolge: abmelden=' + ab + ' reset=' + re + ' loeschen=' + de;
  });

  // ================================================ Karls Textliste (v38)
  /* Karl hat am 27.08.2026 zehn Erklaertexte gestrichen und vier gekuerzt. Geprueft wird
     nicht, dass Text FEHLT -- das waere eine Pruefung, die jede spaetere Verbesserung
     bestraft -- sondern das, was beim Streichen kaputtgehen KANN. */

  /* 🔴 Der Regelkreis hatte fuer "zu wenig Wiegungen" einen eigenen Text. Faellt der
     ersatzlos weg, ist `inhalt` undefiniert und im Bild steht das Wort "undefined". */
  t('Bei zu wenigen Wiegungen steht kein "undefined" da', () => {
    const mW = profile.weights, mV = view, mK = JSON.stringify(profile.kcal||null);
    profile.weights = [{date: Date.now(), kg: 80}];        // nur EINE Wiegung
    kcalInit(); profile.kcal.art = 'abnehmen';             // Vorhaben steht -> Regelkreis laeuft
    view = 'koerper'; renderKoerper();
    const txt = document.getElementById('app').textContent;
    profile.weights = mW; if(mK !== 'null') profile.kcal = JSON.parse(mK); view = mV;
    return txt.indexOf('undefined') === -1 || 'im Bild steht "undefined"';
  });
  t('Bei zu wenigen Wiegungen steht auch keine leere Karte da', () => {
    const mW = profile.weights, mV = view, mK = JSON.stringify(profile.kcal||null);
    profile.weights = [{date: Date.now(), kg: 80}];
    kcalInit(); profile.kcal.art = 'abnehmen';
    view = 'koerper'; renderKoerper();
    const txt = document.getElementById('app').textContent;
    profile.weights = mW; if(mK !== 'null') profile.kcal = JSON.parse(mK); view = mV;
    return txt.indexOf('Waage und Essen im Abgleich') === -1 || 'die Ueberschrift steht noch da';
  });
  /* ⚠️ Der Push-Stand darf nicht ersatzlos verschwinden -- gestrichen war die
     Erklaerung, nicht der Zustand. Sonst steht dort dauerhaft "wird geprueft ...". */
  t('Der Push-Stand nennt weiterhin An oder Aus', () => {
    const quelle = document.documentElement.innerHTML;
    return /stand\.textContent = an \? 'An' : 'Aus'/.test(quelle)
      || 'der Zustand wird nicht mehr gesetzt';
  });
  /* ➡️ Umgedreht am 03.09.2026 (Karls Ansage: den Zaehler entfernen). Bis dahin verlangte
     diese Pruefung genau den Satz, der jetzt weg soll -- sie haette den Umbau rot gemeldet.
     ⚠️ Geprueft wird jetzt beides: der Satz ist weg UND der Stand ist trotzdem ablesbar
     (die Kopfzeile „X von 35 XP"). Nur „ist weg" waere auch gruen, wenn die ganze Karte
     verschwunden waere. */
  t('Der Aufgaben-Zaehler ist weg, der Stand steht trotzdem da', () => {
    const mV = view; view = 'erfolge'; renderErfolge();
    const txt = document.getElementById('app').textContent;
    view = mV;
    if(/Aufgaben? offen/.test(txt)) return 'der Zaehler steht noch da';
    return /von \d+ XP/.test(txt) || 'der Tagesstand ist gar nicht mehr ablesbar';
  });

  // ================================================ Postfach: gelesen bleibt gelesen (v37)
  /* \U0001f534 Karls Meldung: "die rote Zahl bei den Einstellungen geht nicht weg, wenn ich den
     Postkasten oeffne." Dahinter lagen ZWEI Fehler uebereinander -- und der zweite haette den
     ersten ueberlebt, deshalb steht fuer jeden eine eigene Pruefung hier. */

  const GEL_KEY = 'gymlog:postfach-gelesen';
  const postfachSetzen = (l) => { localStorage.setItem(POST_KEY, JSON.stringify(l));
                                  localStorage.removeItem(GEL_KEY); };

  // ---- Fehler 1: das Oeffnen hat nichts abgehakt ----
  t('Das Oeffnen des Postfachs nimmt die rote Zahl weg', () => {
    const mV = view;
    postfachSetzen([{id:'a', nummer:1, text:'x', antwort:'Hi', gelesen_am:null, erstellt:new Date().toISOString()}]);
    const vorher = postfachUngelesen();
    view = 'meldung'; renderMeldung();
    const nachher = postfachUngelesen();
    view = mV; postfachSetzen([]);
    return (vorher === 1 && nachher === 0) || 'vorher=' + vorher + ' nachher=' + nachher;
  });
  /* 🔴 Nachgebessert, weil die Gegenprobe nicht gebissen hat: ohne das setNav() vorweg
     war nie eine Zahl da, die haette verschwinden koennen -- die Pruefung war gruen, egal ob
     renderMeldung() die Leiste nachzieht oder nicht. Erst wird die Zahl also GEZEICHNET. */
  t('Auch die Zahl an der Leiste ist danach weg', () => {
    const mV = view;
    postfachSetzen([{id:'a', nummer:1, text:'x', antwort:'Hi', gelesen_am:null, erstellt:new Date().toISOString()}]);
    setNav();
    const stand = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    if(!stand) return 'die Zahl stand vorher schon nicht da - Pruefung sagt nichts aus';
    view = 'meldung'; renderMeldung();
    const punkt = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    view = mV; postfachSetzen([]);
    return punkt === null || 'die Zahl steht noch da: ' + punkt.textContent;
  });
  /* \u26a0\ufe0f Sie darf aber nicht in dem Moment verschwinden, in dem man hinsieht -- sonst
     erfaehrt man nie, WELCHE Antwort neu war. */
  t('Die neue Antwort bleibt beim Besuch hervorgehoben', () => {
    const mV = view;
    postfachSetzen([{id:'a', nummer:1, text:'x', antwort:'Hi', gelesen_am:null, erstellt:new Date().toISOString()}]);
    view = 'meldung'; renderMeldung();
    const ersteAnsicht = document.querySelectorAll('#app .meld.neu').length;
    renderMeldung();                       // zweites Zeichnen im selben Besuch
    const nochDa = document.querySelectorAll('#app .meld.neu').length;
    view = mV; postfachSetzen([]);
    return (ersteAnsicht === 1 && nochDa === 1) || 'erst=' + ersteAnsicht + ' dann=' + nochDa;
  });
  t('Beim naechsten Besuch ist nichts mehr neu', () => {
    const mV = view, mS = session;
    postfachSetzen([{id:'a', nummer:1, text:'x', antwort:'Hi', gelesen_am:null, erstellt:new Date().toISOString()}]);
    if(!session) session = { access_token:'test' };
    view = 'meldung'; render();            // hin
    view = 'home';    render();            // weg -- hier wird die Besuchsliste geleert
    view = 'meldung'; render();            // und wieder hin
    const neu = document.querySelectorAll('#app .meld.neu').length;
    view = mV; session = mS; postfachSetzen([]); render();
    return eq(neu, 0);
  });
  t('Eine Meldung ohne Antwort wird nicht abgehakt', () => {
    const mV = view;
    postfachSetzen([{id:'a', nummer:1, text:'x', antwort:null, gelesen_am:null, erstellt:new Date().toISOString()}]);
    view = 'meldung'; renderMeldung();
    const l = JSON.parse(localStorage.getItem(POST_KEY));
    view = mV; postfachSetzen([]);
    return l[0].gelesen_am == null || 'wurde abgehakt, obwohl keine Antwort da ist';
  });

  // ---- Fehler 2: der Server hat die Marke wieder ueberschrieben ----
  /* \U0001f534 Das ist der Fehler, der den ersten ueberlebt haette. postfachHolen() legt die
     Serverzeilen ueber die Spiegelung -- solange dort noch `gelesen_am: null` steht, waere die
     rote Zahl sofort wieder da. Ohne Netz sogar dauerhaft. */
  t('Eine Serverzeile macht eine gelesene Antwort nicht wieder auf', () => {
    localStorage.removeItem(GEL_KEY);
    gelesenLokalMerken('a');
    const vomServer = [{id:'a', antwort:'Hi', gelesen_am:null}];
    gelesenLokalAnwenden(vomServer);
    localStorage.removeItem(GEL_KEY);
    return vomServer[0].gelesen_am != null || 'der Server hat die Marke ueberschrieben';
  });
  /* 🔴 Und derselbe Fall einmal durch den ECHTEN Weg, nicht nur durch den Baustein.
     Die Gegenprobe (Aufruf aus postfachHolen entfernen) liess vorher nichts umfallen -- genau
     die Luecke, die heute schon zweimal aufgetreten ist: geprueft war das Teil, nicht sein
     Einbau. Server und Anmeldung sind dafuer hier vorgetaeuscht. */
  await tA('Auch der echte Abruf laesst die gelesene Antwort zu', async () => {
    const mF = window.fetch, mE = window.ensureToken, mS = session;
    localStorage.removeItem(GEL_KEY);
    postfachSetzen([]);
    gelesenLokalMerken('a');
    session = { access_token:'test' };
    window.ensureToken = async () => true;
    window.fetch = async () => ({ ok:true, json: async () => [{id:'a', nummer:1, text:'x',
      antwort:'Hi', gelesen_am:null, erstellt:new Date().toISOString()}] });
    let offen = -1;
    try { await postfachHolen(); offen = postfachUngelesen(); }
    finally { window.fetch = mF; window.ensureToken = mE; session = mS;
              localStorage.removeItem(GEL_KEY); postfachSetzen([]); }
    return offen === 0 || 'nach dem Abruf standen wieder ' + offen + ' ungelesene da';
  });
  t('Weiss der Server es selbst, wird die Kennung wieder vergessen', () => {
    localStorage.removeItem(GEL_KEY);
    gelesenLokalMerken('a');
    gelesenLokalAnwenden([{id:'a', antwort:'Hi', gelesen_am:'2026-08-27T10:00:00Z'}]);
    const rest = gelesenLokal();
    localStorage.removeItem(GEL_KEY);
    return eq(rest.length, 0);
  });
  // \u26a0\ufe0f Sonst waechst die Liste mit jeder je gelesenen Antwort weiter.
  t('Faellt die Zeile aus den 30 Tagen, geht die Kennung mit', () => {
    localStorage.removeItem(GEL_KEY);
    gelesenLokalMerken('uralt');
    gelesenLokalAnwenden([{id:'b', antwort:'Hi', gelesen_am:null}]);
    const rest = gelesenLokal();
    localStorage.removeItem(GEL_KEY);
    return eq(rest.length, 0);
  });
  t('Eine fremde Antwort wird nicht mitabgehakt', () => {
    localStorage.removeItem(GEL_KEY);
    gelesenLokalMerken('a');
    const rows = [{id:'a', antwort:'Hi', gelesen_am:null}, {id:'b', antwort:'Auch', gelesen_am:null}];
    gelesenLokalAnwenden(rows);
    localStorage.removeItem(GEL_KEY);
    return rows[1].gelesen_am == null || 'auch b wurde abgehakt';
  });

  // ================================================ Erfolgs-Symbole (v36)
  // Karls Ansage: "bei den Achievements SVG-Dateien benutzen."
  t('Jeder Erfolg hat ein Symbol, das es auch gibt', () => {
    const fehlt = ERFOLGE.filter(e => !e.svg || !ERFOLG_SVG[e.svg]);
    return fehlt.length === 0 || 'ohne Symbol: ' + fehlt.map(e => e.id + '/' + e.svg).join(', ');
  });
  // ⚠️ Zwei Erfolge mit demselben Bild waeren im Katalog nicht zu unterscheiden - genau
  // das war der Grund, sie ueberhaupt zu zeichnen.
  t('Kein Symbol wird zweimal vergeben', () => {
    const gesehen = {}, doppelt = [];
    ERFOLGE.forEach(e => { if (gesehen[e.svg]) doppelt.push(e.svg); gesehen[e.svg] = 1; });
    return doppelt.length === 0 || 'doppelt: ' + doppelt.join(', ');
  });
  t('Es sind keine Emojis mehr im Katalog', () => {
    const mitEmoji = ERFOLGE.filter(e => e.em);
    return mitEmoji.length === 0 || mitEmoji.length + ' Erfolge haben noch ein Emoji';
  });
  t('Die drei Zustaende sehen verschieden aus', () => {
    const e = ERFOLGE[0];
    const zu = erfolgSvg(e, 'zu'), auf = erfolgSvg(e, 'auf'), frisch = erfolgSvg(e, 'frisch');
    return (/erf-zu/.test(zu) && !/erf-zu|erf-gold/.test(auf) && /erf-gold/.test(frisch))
      || 'zu/auf/frisch nicht unterscheidbar';
  });
  // 🔴 Ein unbekannter Schluessel darf keine leere Luecke hinterlassen - lieber ein
  // Ersatzbild als eine Zeile, in der neben dem Namen nichts steht.
  t('Ein unbekanntes Symbol faellt auf ein Ersatzbild zurueck', () => {
    const svg = erfolgSvg({ svg: 'gibtsnicht' }, 'auf');
    return /<path/.test(svg) || 'leeres Bild: ' + svg;
  });
  /* ⚠️ Seit dem 27.08.2026 tragen auch die drei Tagesaufgaben ein Bild statt eines
     Hakens -- die Zahl auf dieser Seite ist also Erfolge PLUS Aufgaben. Vorher stand hier
     `ERFOLGE.length` allein, und die Pruefung fiel um, obwohl nichts kaputt war. */
  t('Die Erfolgs-Seite zeigt Bilder statt Emojis', () => {
    const merkV = view; view = 'erfolge'; renderErfolge();
    const bilder = document.querySelectorAll('#app .erf-ico').length;
    view = merkV;
    const soll = ERFOLGE.length + AUFGABEN.length;
    return bilder === soll || bilder + ' Bilder statt ' + soll;
  });
  t('Jede Tagesaufgabe hat ein Symbol, das es gibt', () => {
    const fehlt = AUFGABEN.filter(a => !a.svg || !ERFOLG_SVG[a.svg]);
    return fehlt.length === 0 || 'ohne Symbol: ' + fehlt.map(a => a.id).join(', ');
  });
  t('Keine Tagesaufgabe zeigt mehr einen Haken', () => {
    const merkV = view; view = 'erfolge'; renderErfolge();
    const q = document.getElementById('app').innerHTML;
    view = merkV;
    return (q.indexOf('✅') === -1 && q.indexOf('⬜') === -1) || 'da steht noch ein Haken';
  });

  // ================================================ Plan teilen (v35)
  /* Karls Idee: "kann man den Link sonst verpacken? In eine Ueberschrift z.B."
     🔴 Was mit einem Link passiert, entscheidet der Empfaenger. Discord kann ihn hinter
     zwei Worten verstecken, WhatsApp nicht. Geprueft wird deshalb, dass die App die Formen
     richtig BAUT -- nicht, dass ein fremdes Programm sie richtig anzeigt. */
  t('Der Teilen-Dialog geht auf und kennt die Adresse', () => {
    const pr = activeProg();
    sharePlan(pr.id);
    const m = document.getElementById('modal');
    const offen = m.classList.contains('show');
    const url = m.dataset.url || '';
    const knoepfe = m.querySelectorAll('[data-act^="teile-"]').length;
    closeModal();
    return (offen && url.indexOf('#p=') > -1 && knoepfe >= 3)
      || 'offen=' + offen + ' url=' + url.slice(0, 30) + ' knoepfe=' + knoepfe;
  });
  t('Ein Plan ohne Trainings wird nicht geteilt', () => {
    const merk = programs;
    programs = [{ id:'leer', name:'Leer', plans:[] }];
    const merkProg = profile.prog; profile.prog = 'leer';
    sharePlan('leer');
    const offen = document.getElementById('modal').classList.contains('show');
    closeModal(); programs = merk; profile.prog = merkProg; bindPlans();
    return offen === false || 'Dialog ging trotzdem auf';
  });
  /* ⚠️ Runde und eckige Klammern im Plannamen zerreissen die Discord-Schreibweise:
     aus `[Plan (neu)](adresse)` wird bei Discord ein halber Link und sichtbarer Rest. */
  t('Klammern im Plannamen zerreissen den Discord-Link nicht', () => {
    const titel = 'Plan (neu) [alt]';
    const gebaut = `[${titel.replace(/[\[\]()]/g,'')}](https://x.y/#p=z1)`;
    return (gebaut === '[Plan neu alt](https://x.y/#p=z1)')
      || 'kam heraus: ' + gebaut;
  });
  // Die Vorschau-Karte ist das Einzige, was auch bei WhatsApp wirkt.
  t('Die Seite bringt eine Vorschau-Karte mit', () => {
    const noetig = ['og:title', 'og:description', 'og:image', 'og:url'];
    const fehlt = noetig.filter(n => !document.querySelector('meta[property="' + n + '"]'));
    return fehlt.length === 0 || 'fehlt: ' + fehlt.join(', ');
  });
  t('Das Vorschau-Bild steht mit voller Adresse da', () => {
    const el = document.querySelector('meta[property="og:image"]');
    const v = el ? el.getAttribute('content') : '';
    // Ein relativer Pfad taugt hier nicht - der Messenger holt das Bild von aussen.
    return /^https:\/\//.test(v) || 'og:image ist relativ: ' + v;
  });

  // ================================================ Training beenden (v34)
  /* \U0001f534 Karls Meldung: "wenn ich auf Training beenden gehe, wird das Training einfach
     verworfen. Liegt es daran, dass das Training nicht komplett abgeschlossen wurde? Aber
     das waere nicht richtig."

     Es lag genau daran. Bis hierher entschied allein der Haken, ob ein Satz existiert -- wer
     80 kg und 8 Wiederholungen eintippte und nicht abhakte, hatte fuer die App nichts getan,
     und die ganze Einheit verschwand hinter einem Hinweis, der nach 1,8 s weg war. */

  // Ein laufendes Training bauen. Zurueckgesetzt wird in jeder Pruefung selbst.
  const laufendesTraining = (saetze) => ({
    id: 'test-' + Math.random(), date: Date.now() - 600000, planName: 'Testtag',
    exercises: [{ name: 'Bankdruecken', icon: 'press', sets: saetze }]
  });

  t('Eingetragene Saetze zaehlen auch ohne Haken', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight: 80, reps: 8, done: false },
                                { weight: 80, reps: 7, done: false }]);
    finishWorkout();
    const gespeichert = sessions.length;
    const saetze = gespeichert ? sessions[0].entries[0].sets.length : 0;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return (gespeichert === 1 && saetze === 2)
      || 'Einheiten=' + gespeichert + ' Saetze=' + saetze;
  });
  // \u26a0\ufe0f Die Felder sind leer, solange niemand tippt (Vorschlaege stehen als Platzhalter).
  // Ein geplanter, aber nicht gemachter Satz darf deshalb weiterhin nichts beitragen.
  t('Leere Saetze zaehlen weiterhin nicht', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight: 80, reps: 8, done: false },
                                { weight: '',  reps: '', done: false }]);
    finishWorkout();
    const saetze = sessions.length ? sessions[0].entries[0].sets.length : 0;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return eq(saetze, 1);
  });
  // Dasselbe Nachziehen wie beim Abhaken von Hand: fehlende Wiederholungen bekommen die
  // untere Zahl des Zielbereichs, sonst waere das Volumen dieses Satzes null.
  t('Fehlende Wiederholungen werden nachgezogen', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight: 80, reps: '', done: false }]);
    finishWorkout();
    const r = sessions.length ? +sessions[0].entries[0].sets[0].reps : 0;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return r > 0 || 'Wiederholungen blieben bei ' + r;
  });
  // \U0001f534 Sonst verloere Karl den Rekord-Bonus fuer genau die Saetze, die er getippt hat.
  t('Ein Rekord wird auch ohne Haken vermerkt', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    // Seit 14.09.2026 braucht ein Rekord einen Wert von einem frueheren Tag.
    sessions = [{ id:'vor', date: Date.now() - 3*864e5, xp:0, pr:0,
      entries:[{ name:'Bankdruecken', sets:[{ done:true, weight:150, reps:5 }] }] }];
    active = laufendesTraining([{ weight: 200, reps: 5, done: false }]);
    finishWorkout();
    const pr = sessions.length ? sessions[sessions.length-1].pr : -1;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return pr === 1 || 'Rekorde gezaehlt: ' + pr;
  });
  // 🔴 Der Einbau, nicht nur die Funktion: finishWorkout muss rekordeDerEinheit auch nehmen.
  t('Beenden: drei schwerere Saetze geben EINMAL Rekord-XP', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [{ id:'vor', date: Date.now() - 3*864e5, xp:0, pr:0,
      entries:[{ name:'Bankdruecken', sets:[{ done:true, weight:80, reps:5 }] }] }];
    active = laufendesTraining([{ weight: 85, reps: 5, done: true }, { weight: 85, reps: 5, done: true },
                                { weight: 90, reps: 5, done: false }]);
    finishWorkout();
    const s = sessions[sessions.length-1];
    const ok = !!(s && s.id !== 'vor' && s.pr === 1 && s.xp === sessXP(s.entries, 1));
    const txt = s ? 'pr=' + s.pr + ' xp=' + s.xp : 'nichts gespeichert';
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return ok || txt;
  });
  t('Beenden: beim ersten Mal keine Rekord-XP', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight: 60, reps: 8, done: true }, { weight: 60, reps: 8, done: true }]);
    finishWorkout();
    const pr = sessions.length ? sessions[0].pr : -1;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return pr === 0 || 'Rekorde gezaehlt: ' + pr;
  });
  /* \U0001f534 Und der Fall, der Karl den Abend gekostet haette: wirklich nichts drin. Frueher
     war die Einheit dann weg -- ohne Nachfrage, ohne Rueckweg. Jetzt bleibt sie stehen und
     der Hinweis sagt, was los ist. Wegwerfen kann Karl selbst, dafuer gibt es Abbrechen. */
  t('Ohne jede Eingabe wird nicht mehr stillschweigend verworfen', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight: '', reps: '', done: false }]);
    finishWorkout();
    const nochDa = !!active, nichtsGespeichert = sessions.length === 0;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return (nochDa && nichtsGespeichert)
      || 'Einheit noch da=' + nochDa + ' nichts gespeichert=' + nichtsGespeichert;
  });
  /* 🔴 Und der Einbau, nicht nur das Teil: `finishWorkout` muss die geplante Zahl auch
     wirklich mitschreiben. Ohne das bliebe `soll` fuer immer leer, `suggest` faende nie
     etwas vor und der reparierte Schutz waere erneut wirkungslos -- diesmal leiser. */
  t('Die geplante Satzzahl wird mitgeschrieben', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight:60, reps:10, done:true },
                                { weight:60, reps:9,  done:true },
                                { weight:'', reps:'', done:false }]);   // dritter nicht gemacht
    finishWorkout();
    const e = sessions.length ? sessions[0].entries[0] : null;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    if(!e) return 'nichts gespeichert';
    return (e.soll === 3 && e.sets.length === 2)
      || 'soll=' + e.soll + ' gespeichert=' + e.sets.length;
  });
  t('Der Aufwaermsatz zaehlt auch beim Speichern nicht ins Soll', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight:40, reps:10, done:true, warm:true },
                                { weight:60, reps:10, done:true }]);
    finishWorkout();
    const e = sessions.length ? sessions[0].entries[0] : null;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return (e && e.soll === 1) || 'soll=' + (e && e.soll);
  });

  t('Ein abgehakter Satz zaehlt weiterhin, auch ohne Gewicht', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    sessions = [];
    active = laufendesTraining([{ weight: '', reps: 12, done: true }]);
    finishWorkout();
    const gespeichert = sessions.length;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return eq(gespeichert, 1);
  });
  // Aufwaermsaetze zaehlen nicht ins Volumen - das war vorher so und bleibt so.
  t('Ein eingetragener Aufwaermsatz bringt keinen Rekord', () => {
    const mA = active, mS = sessions, mX = profile.xp, mV = view;
    // Bestwert 100 von frueher: nur der Aufwaermsatz (300) laege darueber.
    sessions = [{ id:'vor', date: Date.now() - 3*864e5, xp:0, pr:0,
      entries:[{ name:'Bankdruecken', sets:[{ done:true, weight:100, reps:5 }] }] }];
    active = laufendesTraining([{ weight: 300, reps: 5, done: false, warm: true },
                                { weight: 60,  reps: 8, done: false }]);
    finishWorkout();
    const pr = sessions.length ? sessions[sessions.length-1].pr : -1;
    active = mA; sessions = mS; profile.xp = mX; view = mV; closeModal();
    return eq(pr, 0);
  });

  // ================================================ Nummern statt Namen (v34)
  /* \U0001f534 Die wichtigste Pruefung im ganzen Link-Teil, und sie prueft keine Funktion,
     sondern eine ZUSAGE: die Uebungs-Bibliothek ist ab dem 27.08.2026 anhaengend. Ein Link
     enthaelt Nummern, keine Namen -- verschiebt sich ein Eintrag, zeigt jeder alte Link
     still auf die falsche Uebung. "Still" ist das Problem: eine falsche Nummer sieht aus
     wie eine richtige, und niemand merkt es, bis jemand mit dem falschen Gewicht dasteht.
     Faellt diese Pruefung um, ist nicht sie kaputt -- dann wurde umsortiert. */
  t('Die Uebungs-Bibliothek ist nicht umsortiert worden', () => {
    if (EXNAMEN.length < LIB_LAENGE) return 'Bibliothek ist kuerzer geworden: ' + EXNAMEN.length + ' statt ' + LIB_LAENGE;
    if (EXNAMEN[0] !== LIB_ERSTER) return 'erster Eintrag ist jetzt: ' + EXNAMEN[0];
    if (EXNAMEN[LIB_LAENGE - 1] !== LIB_LETZTER) return 'Eintrag ' + (LIB_LAENGE-1) + ' ist jetzt: ' + EXNAMEN[LIB_LAENGE-1];
    return true;
  });
  t('Jede Nummer zeigt auf genau einen Namen', () => {
    const doppelt = EXNAMEN.filter((n, i) => EXNUMMER.get(n) !== i && EXNAMEN.indexOf(n) === i);
    return doppelt.length === 0 || 'Nummer zeigt woanders hin: ' + doppelt.slice(0,3).join(', ');
  });

  t('Eine bekannte Uebung wird zur blossen Nummer', () => {
    const x = ueNutzlast({ name: EXNAMEN[0], sets: 3, vol: 'high' });
    return typeof x === 'number' || 'kam heraus: ' + JSON.stringify(x);
  });
  // \u26a0\ufe0f Karls eigene Uebungen kennt die Bibliothek nicht - die muessen als Text mit,
  // sonst faellt beim Empfaenger genau das weg, was Karl selbst angelegt hat.
  t('Eine eigene Uebung bleibt als Text erhalten', () => {
    const x = ueNutzlast({ name: 'Karls Spezialuebung XYZ', sets: 3, vol: 'high' });
    return x === 'Karls Spezialuebung XYZ' || 'kam heraus: ' + JSON.stringify(x);
  });
  t('Abweichende Satzzahl und Volumen gehen nicht verloren', () => {
    const a = ueAusNutzlast(ueNutzlast({ name: EXNAMEN[0], sets: 5, vol: 'low' }));
    return (a[0] === EXNAMEN[0] && a[1] === 5 && a[2] === 'l') || 'kam heraus: ' + JSON.stringify(a);
  });
  t('Der Wdh-Bereich 8-14 und ein eigener ueberstehen das Teilen', () => {
    const geht = v => { const a = ueAusNutzlast(ueNutzlast({ name: EXNAMEN[0], sets: 4, vol: v })); return volAusCode(a[2]); };
    return eq([geht('8-14'), geht('5-5'), geht('low'), geht('high')].join(' '), '8-14 5-5 low high');
  });
  /* 🔴 Den Link schreibt ein Fremder: was kein Bereich ist, darf nicht in den Plan (und von da in die Seite). */
  t('Ein gefaelschter Wdh-Bereich aus dem Link wird verworfen', () => {
    const boese = ['<img src=x onerror=alert(1)>', '8-14"><b>', '12-8', '0-5', 'x', {a:1}, null, 999];
    const durch = boese.filter(b => volAusCode(b) !== 'high' || volAusCode(ueAusNutzlast([0, 3, b])[2]) !== 'high');
    return durch.length === 0 || 'kam durch: ' + JSON.stringify(durch);
  });
  t('Der Normalfall kommt unveraendert zurueck', () => {
    const a = ueAusNutzlast(ueNutzlast({ name: EXNAMEN[0], sets: 3, vol: 'high' }));
    return (a[0] === EXNAMEN[0] && a[1] === 3 && a[2] === 'h') || 'kam heraus: ' + JSON.stringify(a);
  });
  /* \U0001f534 Der Empfaenger auf einem aelteren Stand. Lieber eine Uebung weniger als eine
     falsche: eine Nummer, die es hier nicht gibt, darf NICHT auf den naechstbesten Namen
     zeigen. Und gesagt werden muss es auch - deshalb `verloren`. */
  t('Eine unbekannte Nummer wird weggelassen, nicht geraten', () => {
    return ueAusNutzlast(999999) === null || 'unbekannte Nummer hat einen Namen bekommen';
  });
  t('Der Empfaenger erfaehrt, dass etwas fehlt', () => {
    const p = v3ZuPlan([4, 'Test', [['Tag A', 0, 0, [0, 999999]]]]);
    return (p && p.verloren === 1 && p.p[0].e.length === 1)
      || 'verloren=' + (p && p.verloren) + ' uebrig=' + (p && p.p[0] && p.p[0].e.length);
  });
  // \u26a0\ufe0f v3-Links von heute Nachmittag muessen weiter gehen - sie stehen schon in einem
  // Chat. Dasselbe gilt fuer v2 von gestern, das prueft der Block darueber.
  t('v3-Links werden weiterhin gelesen', () => {
    const p = v3ZuPlan([3, 'Alt', [['Tag A', 0, 0, [['Bankdruecken', 4, 'h']]]]]);
    return (p && p.p.length === 1 && p.p[0].e[0][0] === 'Bankdruecken' && p.p[0].e[0][1] === 4)
      || 'v3 kam nicht durch: ' + JSON.stringify(p);
  });
  await tA('Der ganze Weg: Plan -> Link -> Plan', async () => {
    const pr = activeProg();
    const roh = JSON.stringify(planNutzlast(pr));
    const zurueck = v3ZuPlan(JSON.parse(await entpacke(await packe(roh))));
    const echt = (pr.plans || []).filter(x => (x.exercises || []).some(e => e.name));
    if (!zurueck) return 'nichts zurueckbekommen';
    if (zurueck.verloren) return zurueck.verloren + ' Uebungen unterwegs verloren';
    if (zurueck.p.length !== Math.min(10, echt.length)) return zurueck.p.length + ' statt ' + echt.length + ' Trainings';
    const a = zurueck.p[0], b = echt[0];
    const namenGleich = a.e.map(x => x[0]).join('|') === b.exercises.filter(e=>e.name).map(e=>e.name).join('|');
    return namenGleich || 'Namen weichen ab:\n' + a.e.map(x=>x[0]).join('|') + '\n' + b.exercises.map(e=>e.name).join('|');
  });
  /* Die Zahl, um die es Karl ging. Kein Richtwert aus der Luft: der alte Link wird daneben
     gebaut und gemessen.
     ⚠️ Die Schwelle steht bei 2, nicht bei 3, und das ist kein Nachgeben. Der
     Standardplan hier ist klein; bei ihm faellt die feste Grundlast (Plan- und Trainings-
     namen) staerker ins Gewicht als die Uebungen. Gemessen: **Standardplan 435 -> 177
     (Faktor 2,5)**, ein Vier-Tage-Plan mit 23 Uebungen **1.050 -> 198 (Faktor 5,3)**.
     Der Gewinn waechst also genau dort, wo Karls Beschwerde herkam -- bei den langen. */
  await tA('Der Link ist mindestens doppelt so kurz wie vorher', async () => {
    const pr = activeProg();
    const alt  = planCode(pr).length;
    const neu  = 1 + (await packe(JSON.stringify(planNutzlast(pr)))).length;
    return neu * 2 <= alt || 'neu=' + neu + ' alt=' + alt + ' (Faktor ' + (alt/neu).toFixed(1) + ')';
  });

  // 🗑️ Hier standen bis zum 29.08.2026 zwei Pruefungen zur Tagesaufgabe „Reingeschaut"
  // (Reihenfolge beim Start, Nachfassen beim Zurueckkommen in die App). Beide sind mit der
  // Aufgabe weggefallen -- es gibt kein XP mehr fuers blosse Oeffnen, Karls Ansage.
  // ⚠️ Was von ihnen BLEIBEN muss, steht jetzt oben bei „Keine Aufgabe fuers blosse
  // Oeffnen der App": dass die Startfolge sie auch wirklich nicht mehr abhakt.
  // 🔴 Damit diese Textsuche greifen kann, darf der Aufruf auch in KOMMENTAREN nicht mehr
  // woertlich dastehen -- eine Textsuche unterscheidet Prosa nicht von Code. Am 29.08. war
  // die Pruefung genau deshalb einmal rot, obwohl kein Aufruf mehr existierte.

  // Die Groessenordnung: rund 8.000 von 42.240 XP bis Gigachad. Fuer jeden einzelnen muss die
  // Arbeit trotzdem gemacht werden - es ist ein Bonus auf Geleistetes, keine Abkuerzung.
  t('Alle Erfolge zusammen sind keine Abkuerzung nach Gigachad', () => {
    const summe = ERFOLGE.reduce((n, e) => n + (e.xp || 0), 0);
    const bisGiga = xpForLevel(50);
    const anteil = summe / bisGiga;
    return (anteil > 0.05 && anteil < 0.35)
      || 'Anteil ' + (anteil * 100).toFixed(0) + '% von ' + bisGiga + ' XP';
  });
  t('Die Ansicht nennt die XP eines offenen Erfolgs', () => {
    const merkS = sessions, merkE = profile.erfolge;
    sessions = []; profile.erfolge = {};
    renderErfolge();
    const txt = document.getElementById('app').textContent;
    sessions = merkS; profile.erfolge = merkE;
    return txt.includes('+2.000') || txt.includes('+2000') || 'keine XP-Angabe gefunden';
  });

  // ================================================ Der neue Reiter
  t('Es gibt einen Erfolge-Reiter in der unteren Leiste', () =>
    !!document.querySelector('#nav button[data-nav="erfolge"]') || 'nicht da');
  /* Karls Ansage vom 27.08.2026: "als 3ter reiter unten zwischen einstellungen und kalorien"
     ✅ 11.09.2026, zweite Aenderung an einem Tag: `profil` kam hinten dazu, und
     `settings` ist ganz aus der Leiste gefallen (Karls Ansage: "Einstellungen koennen
     unten damit aus der Leiste raus").
     ⚠️ Was von der urspruenglichen Ansage bleibt und hier geprueft wird: **Erfolge ist
     der dritte Knopf und steht direkt hinter Kalorien.** Der Nachbar dahinter heisst
     seit heute Profil statt Einstellungen -- die Stelle ist dieselbe geblieben. */
  /* \u2705 11.09.2026 abends, Karls Ansage im Wortlaut: "Also es ist die reinfolge Home,
     Training, Essen, Erfolge, Profil". Vorne kam "Home" dazu, der alte erste Reiter heisst
     jetzt "Training" und steht an zweiter Stelle.
     \u26a0\ufe0f Geprueft wird die REIHENFOLGE als Ganzes und nicht eine einzelne Stelle: Karl
     hat sie an einem Tag dreimal geaendert, und jedes Mal war die Reihenfolge die Ansage. */
  t('Die Reiter stehen in Karls Reihenfolge', () => {
    const reihe = [...document.querySelectorAll('#nav button')].map(b => b.dataset.nav);
    return eq(reihe.join('|'), 'home|training|erfolge|profil');   // Essen seit v0.129 raus
  });
  // ⚠️ renderErfolge() direkt, nicht ueber render(): das prueft `session` und springt ohne
  // Anmeldung ins Login-Fenster. Im Prueframen ist niemand angemeldet.
  t('Die Erfolgs-Ansicht laesst sich zeichnen', () => {
    renderErfolge();
    const txt = document.getElementById('app').textContent;
    return (txt.includes('Erfolge') && txt.includes('Heute')) || 'Inhalt fehlt';
  });
  t('Die Ansicht zeigt jeden Erfolg des Katalogs', () => {
    renderErfolge();
    const txt = document.getElementById('app').textContent;
    const fehlt = ERFOLGE.filter(e => !txt.includes(e.name));
    return fehlt.length === 0 || 'fehlen: ' + fehlt.map(e=>e.name).join(', ');
  });
  t('Der eigene Reiter wird eingefaerbt, wenn man drin ist', () => {
    const merkView = view;
    view = 'erfolge'; setNav();
    const an = document.querySelector('#nav button[data-nav="erfolge"]').classList.contains('on');
    view = merkView; setNav();
    return an || 'bleibt grau';
  });

  // ============================== Fuenf Symbole, kein Text, Profil rechts (11.09.2026)
  /* Karls Entscheidung vom 10.09.2026 im Wortlaut: "Fuenf Symbole, kein Text,
     Profil rechts." */
  t('Die Leiste hat vier Knoepfe (Essen seit v0.129 raus)', () => {
    const n = document.querySelectorAll('#nav button').length;
    return n === 4 || 'es sind ' + n;
  });
  /* 🔴 Und ausdruecklich: das Zahnrad ist WEG. Ohne diese Pruefung koennte es bei einem
     spaeteren Umbau zurueckkommen, ohne dass jemand es merkt -- die Zahl der Knoepfe oben
     stuende dann eben auf fuenf, und niemand wuesste, ob das Absicht war. */
  t('Der Einstellungen-Knopf ist aus der Leiste raus', () => {
    return !document.querySelector('#nav button[data-nav="settings"]')
      || 'das Zahnrad steht wieder in der Leiste';
  });
  t('Profil steht ganz rechts', () => {
    const reihe = [...document.querySelectorAll('#nav button')].map(b => b.dataset.nav);
    return eq(reihe[reihe.length - 1], 'profil');
  });
  /* \U0001f534 DIE Pruefung an dieser Aenderung, und der Grund, warum sie misst statt liest:
     der Text ist weg -- aber die rote Zahl haengt IM Wort-Span (siehe `navZahl`). Waere
     der Span `display:none` statt `font-size:0`, verschwaende die Zahl lautlos mit ihm:
     eine Antwort im Postfach, die niemand sehen kann, und nirgends wird etwas rot.
     Genau die Bauform, die hier schon mehrfach Geld gekostet hat. */
  t('Die Zahl an der Leiste ist trotz fehlendem Text noch zu sehen', () => {
    /* ⚠️ Im Pruefrahmen ist niemand angemeldet, und `body.gate #nav{display:none}`
       blendet die ganze Leiste aus -- gemessen haette man 0 x 0, egal wie richtig das CSS
       ist. Die Klasse wird deshalb fuer die Dauer der Messung abgenommen und danach
       wieder gesetzt. (Beim ersten Lauf am 11.09.2026 war genau das der Fehlschlag: die
       Pruefung mass die Anmeldemaske, nicht die Leiste.) */
    const b = document.body, warGate = b.classList.contains('gate');
    b.classList.remove('gate');
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    setNav();
    const p = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    const r = p ? p.getBoundingClientRect() : null;
    localStorage.removeItem(POST_KEY); setNav();
    if (warGate) b.classList.add('gate');
    if (!r) return 'gar keine Zahl da';
    return (r.width > 8 && r.height > 8)
      || 'sie ist ' + Math.round(r.width) + ' x ' + Math.round(r.height) + ' gross';
  });
  /* 🔴 Und die Gegenprobe zur Messung selbst: haette die Leiste im Pruefrahmen
     weiterhin `display:none`, waere die Pruefung oben ein Gruen ohne Aussage. Deshalb
     wird hier nachgesehen, dass ohne `gate` wirklich etwas zu sehen ist. */
  t('Ohne gate ist die Leiste im Pruefrahmen sichtbar', () => {
    const b = document.body, warGate = b.classList.contains('gate');
    b.classList.remove('gate');
    const r = document.getElementById('nav').getBoundingClientRect();
    if (warGate) b.classList.add('gate');
    return (r.width > 0 && r.height > 0)
      || 'die Leiste bleibt ' + Math.round(r.width) + ' x ' + Math.round(r.height);
  });
  t('Die Beschriftung ist da, aber auf Null geschrumpft', () => {
    const el = document.querySelector('#nav button[data-nav="home"] .navtxt');
    if (!el) return 'kein .navtxt am ersten Knopf';
    const s = getComputedStyle(el);
    if (s.display === 'none') return 'display:none -- damit waere auch die Zahl weg';
    return parseFloat(s.fontSize) === 0 || 'Schriftgroesse ist ' + s.fontSize;
  });
  /* \u26a0\ufe0f Auf dem PC wird die Leiste zur 232 px breiten Seitenleiste, und dort MUSS die
     Schrift zurueck -- fuenf nackte Symbole in einer Spalte waeren kein Instagram,
     sondern kaputt. Die Fensterbreite laesst sich im Pruefrahmen nicht umstellen, also
     wird die Regel selbst gelesen: in der 900-px-Fassung muss `.navtxt` eine
     Schriftgroesse setzen.
     \U0001f534 `r.cssRules && r.cssRules.length` -- NICHT nur `r.cssRules`. Seit Chrome
     Verschachtelung kann, hat jede Style-Regel eine (leere) Liste, und ein leeres Objekt
     ist wahr. Dieselbe Falle hat am 06.09.2026 schon eine Pruefung blind gemacht. */
  t('Auf dem PC bekommt die Beschriftung ihre Schrift zurueck', () => {
    let gefunden = false;
    const fehler = [];
    const suche = (regeln, imPC) => {
      for (const r of Array.from(regeln)) {
        const drin = imPC || !!(r.media && String(r.media.mediaText).indexOf('900px') >= 0);
        if (drin && (r.selectorText || '').indexOf('.navtxt') >= 0 && r.style && r.style.fontSize)
          gefunden = true;
        if (r.cssRules && r.cssRules.length) suche(r.cssRules, drin);
      }
    };
    for (const bl of Array.from(document.styleSheets)) {
      try { suche(bl.cssRules, false); } catch (err) { fehler.push(err.name + ': ' + err.message); }
    }
    if (gefunden) return true;
    return fehler.length ? ('die Regeln waren nicht lesbar - ' + fehler[0])
                         : 'keine .navtxt-Regel mit Schriftgroesse in der PC-Fassung';
  });

  // ---------------------------------------------------------------- Die Profil-Ansicht
  /* ============ Was am Zahnrad hing und mit umziehen musste (11.09.2026) ============
     Karls Ansage: "Also Einstellungen koennen unten damit aus der Leiste raus und der
     Leiste soll so rund und schweben sein und ein bisschen transparent."

     \U0001f534 Die rote Zahl aus dem Postfach hing am Einstellungen-Knopf. `navZahl()` steigt
     bei `!knopf` STILL aus -- waere der Selektor stehengeblieben, waere die Zahl ersatzlos
     verschwunden: eine Antwort, die es gibt und die niemand sieht, und nirgends wird etwas
     rot. Zum zweiten Mal in zwei Tagen dieselbe Bauform an derselben Leiste. */
  t('Die rote Zahl sitzt am Profil-Knopf, nicht mehr am Zahnrad', () => {
    const b = document.body, warGate = b.classList.contains('gate');
    b.classList.remove('gate');
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    setNav();
    const p = document.querySelector('#nav button[data-nav="profil"] .navpunkt');
    const r = p ? p.getBoundingClientRect() : null;
    const text = p ? p.textContent : '';
    localStorage.removeItem(POST_KEY); setNav();
    if (warGate) b.classList.add('gate');
    if (!r) return 'am Profil-Knopf haengt gar keine Zahl';
    if (!(r.width > 8 && r.height > 8)) return 'die Zahl ist ' + Math.round(r.width) + ' x ' + Math.round(r.height);
    return eq(text, '1');
  });
  /* \u26a0\ufe0f Sieben Ansichten haben ihre Markierung verloren, als `settings` aus der Leiste
     fiel. Ohne den neuen Ast in `setNav()` faende die Funktion fuer sie keinen Knopf und
     die Leiste stuende komplett unmarkiert da -- kein Absturz, nur Orientierungslosigkeit. */
  t('Einstellungen, Verlauf und Datenschutz markieren Profil', () => {
    const merk = view;
    const schlecht = [];
    ['settings','history','session','exdetail','admin','privacy','meldung'].forEach(v => {
      view = v; setNav();
      const an = [...document.querySelectorAll('#nav button.on')].map(b => b.dataset.nav);
      if (an.join(',') !== 'profil') schlecht.push(v + '->' + (an.join(',') || 'nichts'));
    });
    view = merk; setNav();
    return schlecht.length === 0 || schlecht.join(' | ');
  });
  /* \U0001f534 Der einzige Weg in die Einstellungen fuehrt seit heute ueber das Profil. Ohne
     Zurueck-Pfeil gaebe es von dort keinen sichtbaren Weg heraus -- vorher war das der
     Reiter in der Leiste, den es nicht mehr gibt. */
  t('Aus den Einstellungen fuehrt ein Pfeil zurueck ins Profil', () => {
    const merk = view, sV = session;
    session = session || {username:'Pruef', access_token:'x', user:{id:'p1', email:'pruef@example.org'}};
    view = 'settings'; renderSettings();
    const h = app.innerHTML;
    view = merk; session = sV;
    const z = h.indexOf('class="zurueck"');
    if (z < 0) return 'kein Zurueck-Pfeil in den Einstellungen';
    return h.slice(z, z + 200).indexOf('data-nav="profil"') >= 0
      || 'der Pfeil zeigt nicht aufs Profil';
  });

  /* ---------------- Die Leiste schwebt (Karls Ansage 11.09.2026) ----------------
     \u26a0\ufe0f Gelesen wird die echte CSS-Regel und nicht `getComputedStyle`: welche Breite der
     Pruefrahmen hat, steht nicht fest -- bei 900 px und mehr gilt die PC-Fassung, und die
     nimmt das Schweben absichtlich zurueck. Eine Messung waere damit je nach Fenster mal
     gruen und mal rot.
     \U0001f534 `r.cssRules && r.cssRules.length` -- NICHT nur `r.cssRules`: seit Chrome
     Verschachtelung kann, hat jede Style-Regel eine (leere) Liste, und ein leeres Objekt
     ist wahr. Dieselbe Falle hat am 06.09.2026 schon eine Pruefung blind gemacht. */
  const navRegel = (imPC) => {
    let gefunden = null;
    const suche = (regeln, drinPC) => {
      for (const r of Array.from(regeln)) {
        const pc = drinPC || !!(r.media && String(r.media.mediaText).indexOf('900px') >= 0);
        const sel = (r.selectorText || '').split(',').map(s => s.trim());
        if (pc === imPC && sel.indexOf('nav') >= 0 && r.style) gefunden = r.style;
        if (r.cssRules && r.cssRules.length) suche(r.cssRules, pc);
      }
    };
    for (const bl of Array.from(document.styleSheets)) {
      try { suche(bl.cssRules, false); } catch (e) {}
    }
    return gefunden;
  };
  /* ============ Die Leiste sass je nach Seite anders hoch (11.09.2026) ============
     Karls Meldung mit zwei Bildern vom selben Moment: "guck dochmal wie unterschiedlich
     hoch die sind". NACHGEMESSEN, gleiche Methode, gleiche Leiste:
       Erfolge (lange Seite, gescrollt)      46,0 pt Abstand nach unten
       Profil  (kurze Seite, scrollt nicht) 104,7 pt   -> 58,7 pt Unterschied

     \U0001f534 Die Ursache lag NICHT an der Leiste: auf einer Seite, die scrollt, schrumpft iOS
     die Browserleiste weg und gibt der Seite mehr Platz. Die Leiste haengt am unteren Rand
     des NUTZBAREN Bereichs -- und der ist auf einer kurzen Seite kleiner. Das Profil war
     die einzige Seite der App, die kuerzer als der Bildschirm ist.
     \u26a0\ufe0f Diese Pruefung haelt die Gegenmassnahme fest. Faellt sie weg, kommt der
     Unterschied zurueck -- und zwar nur auf kurzen Seiten und nur auf dem Handy, also
     genau dort, wo beim Durchsehen am PC niemand hinsieht. */
  t('Jede Seite ist mindestens bildschirmhoch', () => {
    const s = (() => {
      let gefunden = null;
      const suche = (regeln, imPC) => {
        for (const r of Array.from(regeln)) {
          const pc = imPC || !!(r.media && String(r.media.mediaText).indexOf('900px') >= 0);
          const sel = (r.selectorText || '').split(',').map(x => x.trim());
          if (!pc && sel.indexOf('body') >= 0 && r.style && r.style.minHeight) gefunden = r.style.minHeight;
          if (r.cssRules && r.cssRules.length) suche(r.cssRules, pc);
        }
      };
      for (const bl of Array.from(document.styleSheets)) {
        try { suche(bl.cssRules, false); } catch (e) {}
      }
      return gefunden;
    })();
    if (!s) return 'keine Mindesthoehe am body in der Handy-Fassung';
    if (s.indexOf('vh') < 0) return 'die Mindesthoehe haengt nicht am Bildschirm: ' + s;
    /* \U0001f534 `dvh` waere hier falsch und zwar unsichtbar falsch: das ist der GESCHRUMPFTE
       Bereich, die Seite waere darin genau bildschirmhoch und scrollte NICHT -- die
       Browserleiste bliebe stehen und der Unterschied genauso. Auf iOS meint `vh` seit
       jeher den grossen Bereich, und genau der wird gebraucht. */
    if (/\ddvh|\(dvh|\s dvh|dvh/.test(s)) return 'mit dvh gerechnet statt vh: ' + s;
    /* Der Browser schreibt `calc(100vh + 1px)` zu `calc(1px + 100vh)` um -- gefragt wird
       deshalb NUR, ob der eine Pixel drinsteht, nicht an welcher Stelle. Eine Pruefung,
       die an der Schreibweise haengt, prueft die Schreibweise und nicht die Sache. */
    return /1px/.test(s) || 'ohne den einen Pixel Ueberlauf scrollt die Seite nicht: ' + s;
  });

  t('Die Leiste ist rund', () => {
    const s = navRegel(false);
    if (!s) return 'keine nav-Regel in der Handy-Fassung gefunden';
    const r = parseFloat(s.borderRadius);
    return (r > 8) || 'Eckenradius ist ' + (s.borderRadius || 'nicht gesetzt');
  });
  t('Die Leiste klebt nicht mehr unten an', () => {
    const s = navRegel(false);
    if (!s) return 'keine nav-Regel in der Handy-Fassung gefunden';
    const b = s.bottom || '';
    if (!b) return 'kein Abstand nach unten gesetzt';
    if (b === '0px' || b === '0') return 'die Leiste klebt weiter unten an';
    /* \U0001f534 Der Geraete-Balken MUSS in dem Abstand stecken. Ohne ihn stuende die Leiste
       auf einem iPhone im Wischbalken -- genau das, was `padding-bottom` vorher geleistet
       hat und was beim Umbau leicht verlorengeht. */
    return b.indexOf('safe-area-inset-bottom') >= 0
      || 'der Geraete-Balken fehlt im Abstand: ' + b;
  });
  /* \U0001f534 NACHGEMESSEN am 11.09.2026 an Karls Bildschirmfoto (iPhone, 1179 x 2556):
     seitlich kamen die 10 px auf 1,3 pt genau an -- der Abstand nach unten war 108 pt
     statt der angeforderten 44. `env(safe-area-inset-bottom)` meldet dort also viel mehr
     als die 34 pt, mit denen gerechnet wurde. Seitdem ist der Wert gedeckelt.
     \u26a0\ufe0f Diese Pruefung haelt genau den Deckel fest. Ohne ihn haengt die Lage der Leiste
     wieder an einer Zahl, die von hier aus niemand nachmessen kann -- und sie stuende beim
     naechsten Mal wieder mitten auf der Seite, ohne dass irgendwo etwas rot wird. */
  /* ================= Leiste: Profil-Sprung, Blase, keine Emojis (15.09.2026) ================= */
  /* 🔴 Karls Meldung: *„immer wenn ich auf den Profil Reiter switche ist die Leiste ganz kurz oben"*.
     Ursache 1, gemessen: die Scrollposition der alten Seite blieb stehen (Erfolge 1956 -> Profil 1
     in einem Bild). Geprueft am Einbau: ein echter Reiterwechsel ruft scrollTo(0,0), BEVOR die
     neue Seite gezeichnet wird; ein Tipp auf den Reiter, auf dem man steht, nicht. */
  t('Ein Reiterwechsel scrollt nach oben, bevor die neue Seite steht', () => {
    const mS = window.scrollTo, vS = view, seS = session; const log = [];
    session = { username:'Karl', access_token:'x', expires_at:Date.now()+3600e3, user:{ id:'ich', email:'k@example.org' } };
    window.scrollTo = (x, y) => log.push('scroll:' + x + ',' + y + '@' + view);
    try {
      view = 'erfolge'; render();
      reiterZeigen('profil');
      const beimWechsel = log.slice();
      log.length = 0; reiterZeigen('profil');
      if (beimWechsel.length !== 1) return 'beim Wechsel ' + beimWechsel.length + 'x gescrollt';
      if (beimWechsel[0] !== 'scroll:0,0@erfolge') return 'falsch oder zu spaet: ' + beimWechsel[0];
      return log.length === 0 || 'derselbe Reiter scrollt trotzdem';
    } finally { window.scrollTo = mS; view = vS; session = seS; render(); }
  });
  /* 🔴 Ursache 2, gemessen: `translateX(42px)` am Anfang der Einschiebe-Bewegung machte das
     Dokument breiter als den Bildschirm. `overflow-x:clip` am html UND body -- gelesen an der
     echten Regel, nicht am Quelltext. */
  t('Die Einschiebe-Bewegung macht die Seite nicht breiter', () => {
    const regeln = [];
    for (const sh of document.styleSheets) { try { for (const r of sh.cssRules) regeln.push(r); } catch (e) {} }
    const html = regeln.some(r => r.selectorText && /(^|,)\s*html\s*(,|$)/.test(r.selectorText) && r.style.overflowX === 'clip');
    const body = regeln.some(r => r.selectorText && /(^|,)\s*body\s*(,|$)/.test(r.selectorText) && r.style.overflowX === 'clip');
    return (html && body) || 'overflow-x:clip fehlt an ' + (html ? '' : 'html ') + (body ? '' : 'body');
  });
  /* 🔴 Karls Meldung (15.09.2026): *„ich kann nur switchen wenn ich auf den Kacheln wische"*.
     Mit ECHTEN Touch-Ereignissen: Start auf dem leeren Hintergrund unter dem Inhalt (body, nicht
     #app), auf einem Knopf, und -- als Gegenrichtung -- auf der unteren Leiste. */
  const wisch = (ziel, dx) => {
    const x = 200, y = 300;
    const tp = (cx) => new Touch({ identifier: 7, target: ziel, clientX: cx, clientY: y });
    ziel.dispatchEvent(new TouchEvent('touchstart', { bubbles:true, touches:[tp(x)], changedTouches:[tp(x)] }));
    ziel.dispatchEvent(new TouchEvent('touchmove',  { bubbles:true, touches:[tp(x + dx/2)], changedTouches:[tp(x + dx/2)] }));
    ziel.dispatchEvent(new TouchEvent('touchmove',  { bubbles:true, touches:[tp(x + dx)], changedTouches:[tp(x + dx)] }));
    ziel.dispatchEvent(new TouchEvent('touchend',   { bubbles:true, touches:[], changedTouches:[tp(x + dx)] }));
  };
  const mitWischen = (fn) => {
    const vS = view, seS = session, mS = window.scrollTo;
    session = { username:'Karl', access_token:'x', expires_at:Date.now()+3600e3, user:{ id:'ich', email:'k@example.org' } };
    window.scrollTo = () => {};
    try { if (typeof Touch !== 'function' || typeof TouchEvent !== 'function') return 'Touch-Ereignisse gibt es im Pruefrahmen nicht';
          if (window.innerWidth >= 900) return 'Pruefrahmen ist PC-breit (' + window.innerWidth + ')';
          return fn(); }
    finally { view = vS; session = seS; window.scrollTo = mS; render(); }
  };
  t('Wischen geht auch auf dem leeren Hintergrund unter dem Inhalt', () => mitWischen(() => {
    view = 'profil'; render();
    wisch(document.body, 120);                        // nach rechts -> ein Reiter zurueck
    return view === 'erfolge' || 'vom Hintergrund aus nicht gewechselt, view=' + view;
  }));
  t('Wischen geht auch, wenn es auf einem Knopf anfaengt', () => mitWischen(() => {
    view = 'profil'; render();
    const knopf = document.createElement('button'); knopf.textContent = 'Kachel';
    app.appendChild(knopf);
    wisch(knopf, -120);                               // nach links am rechten Rand: bleibt
    const amRand = view;
    view = 'erfolge'; render();
    const k2 = document.createElement('button'); app.appendChild(k2);
    wisch(k2, 120);
    if (amRand !== 'profil') return 'am rechten Rand trotzdem gewechselt: ' + amRand;
    return view === 'training' || 'vom Knopf aus nicht gewechselt, view=' + view;
  }));
  t('Ein Wisch ueber die untere Leiste zieht die Seite nicht weg', () => mitWischen(() => {
    view = 'erfolge'; render();
    wisch(document.querySelector('#nav button[data-nav="home"]'), 120);
    return view === 'erfolge' || 'ueber die Leiste gewechselt, view=' + view;
  }));

  /* Karls Ansage mit dem WhatsApp-Bild: eine Blase um den aktiven Reiter, die beim Wechsel mitkommt. */
  const blaseMessen = () => {
    const b = document.getElementById('navblase'), k = document.querySelector('#nav button.on');
    return { b, k, tr: b ? b.style.transform : '', w: b ? parseFloat(b.style.width) : NaN,
             soll: k ? 'translateX(' + (k.offsetLeft + 4) + 'px)' : '', sollW: k ? k.offsetWidth - 8 : NaN,
             da: b ? b.classList.contains('da') : false };
  };
  t('Die Blase steht unter dem aktiven Reiter und wandert beim Wechsel mit', () => {
    const vS = view, seS = session;
    session = { username:'Karl', access_token:'x', expires_at:Date.now()+3600e3, user:{ id:'ich', email:'k@example.org' } };
    try {
      view = 'home'; render();
      const a = blaseMessen();
      if (!a.b) return 'keine Blase in der Leiste';
      if (!a.k || !a.k.offsetWidth) return 'die Leiste ist im Pruefrahmen nicht sichtbar';
      if (!a.da) return 'die Blase ist nicht eingeblendet';
      if (a.tr !== a.soll) return 'Home: ' + a.tr + ' statt ' + a.soll;
      if (Math.abs(a.w - a.sollW) > 0.5) return 'Home: Breite ' + a.w + ' statt ' + a.sollW;
      reiterZeigen('profil');
      const p = blaseMessen();
      if (p.k.dataset.nav !== 'profil') return 'Profil ist nicht aktiv';
      if (p.tr === a.tr) return 'die Blase ist beim Wechsel stehengeblieben';
      if (p.tr !== p.soll) return 'Profil: ' + p.tr + ' statt ' + p.soll;
      /* ⚠️ „mitkommen" heisst: sie gleitet. Beim Wechsel darf `sofort` NICHT dranstehen. */
      return !p.b.classList.contains('sofort') || 'beim Wechsel springt sie, statt zu gleiten';
    } finally { view = vS; session = seS; render(); }
  });
  t('Die Blase gleitet (Uebergang im CSS), ausser bei reduzierter Bewegung', () => {
    const q = window.APP_QUELLE || ''; if (!q) return 'APP_QUELLE fehlt';
    const b = document.getElementById('navblase'); if (!b) return 'keine Blase';
    const tr = getComputedStyle(b).transitionProperty || '';
    if (tr.indexOf('transform') < 0) return 'kein Uebergang auf transform: ' + tr;
    return /prefers-reduced-motion[^{]*\{\s*#navblase\{/.test(q) || 'keine Ausnahme fuer reduzierte Bewegung';
  });
  /* 🔴 Karls Ansage: *„Ich will nur noch svg Dateien statt Emojis"*. Gesucht wird im Quelltext
     OHNE Kommentare (dort duerfen sie stehen), und \u-Schreibweisen werden vorher aufgeloest --
     sonst schluepfte ein '⚠️' einfach durch.
     ⚠️ Die Bereiche sind absichtlich weiter als „Emoji" im engen Sinn: ✕ ✓ ★ sind Schriftzeichen,
     sehen aber genauso je Geraet anders aus und sassen genau deshalb nie mittig. */
  t('Im Quelltext steht kein Emoji mehr (Kommentare ausgenommen)', () => {
    let q = window.APP_QUELLE || ''; if (!q) return 'APP_QUELLE fehlt';
    q = q.replace(/\/\*[\s\S]*?\*\//g, ' ').replace(/<!--[\s\S]*?-->/g, ' ')
         .replace(/(^|[^:'"`\\])\/\/[^\n]*/g, '$1');
    q = q.replace(/\\u\{([0-9a-fA-F]+)\}/g, (m, h) => String.fromCodePoint(parseInt(h, 16)))
         .replace(/\\u([0-9a-fA-F]{4})/g, (m, h) => String.fromCharCode(parseInt(h, 16)))
         .replace(/\\U([0-9a-fA-F]{8})/g, (m, h) => String.fromCodePoint(parseInt(h, 16)));
    const funde = q.match(/[⌀-⏿☀-➿⬀-⯿]|[\u{1F000}-\u{1FAFF}]/gu) || [];
    return funde.length === 0 || funde.length + ' Zeichen: ' + [...new Set(funde)].join(' ');
  });

  t('Der Abstand der Leiste nach unten ist gedeckelt', () => {
    const s = navRegel(false);
    if (!s) return 'keine nav-Regel in der Handy-Fassung gefunden';
    const b = s.bottom || '';
    return b.indexOf('min(') >= 0 || 'ohne Deckel: bottom=' + (b || 'nicht gesetzt');
  });
  /* \U0001f534 Und die einfache Vorgabe DAVOR. Ein Browser, der `min()` nicht kennt, ueberspringt
     die Zeile -- ohne sie stuende `bottom` auf `auto` und die Leiste klebte OBEN am
     Bildschirm. Im Regelwerk ist sie nicht mehr zu sehen (zwei gleiche Eigenschaften fallen
     dort zu einer zusammen), deshalb wird hier im Quelltext nachgesehen. */
  t('Vor dem Deckel steht eine einfache Vorgabe', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf('bottom:min(calc(env(safe-area-inset-bottom)');
    if (i < 0) return 'die gedeckelte Zeile steht nicht im Quelltext';
    return q.slice(Math.max(0, i - 120), i).indexOf('bottom:14px') >= 0
      || 'keine einfache Vorgabe vor der min()-Zeile';
  });
  /* \u26a0\ufe0f Und das Verhaeltnis, an dem beim naechsten Umbau am ehesten etwas verrutscht:
     der Inhalt jeder Seite muss UEBER der Leiste enden. Gemessen wird die Leiste wirklich,
     statt die Zahlen aus dem Regelwerk gegeneinanderzuhalten. */
  t('Der Inhalt endet oberhalb der Leiste', () => {
    const b = document.body, warGate = b.classList.contains('gate');
    b.classList.remove('gate');
    const nav = document.getElementById('nav');
    const hoehe = nav.getBoundingClientRect().height;
    const unten = parseFloat(getComputedStyle(nav).bottom) || 0;
    const luft  = parseFloat(getComputedStyle(b).paddingBottom) || 0;
    if (warGate) b.classList.add('gate');
    if (!(hoehe > 10)) return 'die Leiste ist ' + Math.round(hoehe) + ' px hoch - nicht messbar';
    return (luft >= unten + hoehe)
      || ('Luft ' + Math.round(luft) + ' px, Leiste braucht ' + Math.round(unten + hoehe) + ' px');
  });

  /* ============ Der Ladeschirm sagt Bescheid (11.09.2026) ============
     Karls Ansage: "mach es doch so das der Balken dann einfach doppelt solange laedt und
     dort dann steht lade neue Version."
     \u2705 Der Punkt dahinter: seit v0.082 laedt die App auf dem Ladeschirm von selbst neu.
     Ohne Hinweis saehe man denselben Schirm zweimal und hielte es fuer einen Haenger. */
  t('Bei einer neuen Fassung laedt der Balken doppelt so lange', () => {
    return splashDauer(true) === splashDauer(false) * 2
      || (splashDauer(false) + ' -> ' + splashDauer(true));
  });
  /* \U0001f534 DIE Pruefung an dieser Aenderung. Der Ladeschirm liegt UEBER der ganzen App; es
     gibt deshalb eine harte Obergrenze, die ihn notfalls wegraeumt. Liefe die Mindestzeit
     darueber hinaus, liefen zwei Uhren gegeneinander: die Obergrenze nimmt den Schirm weg,
     waehrend die Mindestzeit ihn noch haelt. Davor warnt der Kommentar seit dem 23.08.2026 --
     und die verdoppelte Zeit ist der erste Fall, der wirklich nahe herankommt. */
  t('Die doppelte Ladezeit bleibt unter der harten Obergrenze', () => {
    return splashDauer(true) < SPLASH_HOECHSTENS
      || (splashDauer(true) + ' ms Mindestzeit gegen ' + SPLASH_HOECHSTENS + ' ms Obergrenze');
  });
  t('Der Ladeschirm sagt, dass eine neue Fassung kommt', () => {
    return /neue Version/i.test(splashSatz(true)) || 'dort steht: ' + splashSatz(true);
  });
  t('Ohne neue Fassung steht der gewohnte Satz da', () => {
    const s = splashSatz(false);
    return (/Wird geladen/.test(s) && !/Version/i.test(s)) || 'dort steht: ' + s;
  });

  t('Die Leiste ist ein bisschen durchscheinend', () => {
    const s = navRegel(false);
    if (!s) return 'keine nav-Regel in der Handy-Fassung gefunden';
    const bg = s.background || s.backgroundColor || '';
    return bg.indexOf('color-mix') >= 0 || bg.indexOf('rgba') >= 0
      || 'der Hintergrund ist deckend: ' + (bg || 'nicht gesetzt');
  });
  /* \u26a0\ufe0f Und die Gegenrichtung, die genauso wichtig ist: auf dem PC wird die Leiste zur
     232 px breiten Seitenleiste. Runde Ecken, Schlagschatten und Milchglas waeren dort
     ein Kasten, der im Nichts haengt. Was in der PC-Fassung nicht ausdruecklich
     zurueckgenommen wird, bleibt stehen. */
  t('Auf dem PC nimmt die Seitenleiste das Schweben zurueck', () => {
    const s = navRegel(true);
    if (!s) return 'keine nav-Regel in der PC-Fassung gefunden';
    const fehlt = [];
    if (parseFloat(s.borderRadius) !== 0) fehlt.push('Eckenradius ' + (s.borderRadius || 'nicht gesetzt'));
    if ((s.boxShadow || '') !== 'none') fehlt.push('Schatten ' + (s.boxShadow || 'nicht gesetzt'));
    const bg = s.background || s.backgroundColor || '';
    if (bg.indexOf('color-mix') >= 0) fehlt.push('Hintergrund noch durchscheinend');
    return fehlt.length === 0 || fehlt.join(', ');
  });

  /* ============ Ein Kasten statt zwei (11.09.2026) ============
     Karls Meldung: "die 2 oberen Kaesten bitte zusammenfuegen brok ist dort doppelt zu
     sehen das mag ich nicht". */
  /* \U0001f534 Karls Ansage vom 11.09.2026: "Die spaltmasse auf der Profil Seite ueberpruefen."
     Nachgemessen war es:
       Rang-Karte  <-> Kacheln        12 px
       Kacheln     <-> Freunde         4 px   <- aus einem `margin-top:4px`
       Freunde     <-> Einstellungen  12 px
     Ein Spalt war schmaler als die anderen, weil zwei Karten ein eigenes `margin-top`
     trugen und damit die 12 px von `.card` ueberschrieben.
     \u26a0\ufe0f Diese Pruefung MISST, statt im Quelltext zu lesen. Im Quelltext sieht ein
     `margin-top:4px` nach einer Kleinigkeit aus -- auf dem Bildschirm ist es der eine
     Spalt, der nicht stimmt, und den sieht man erst, wenn man danach sucht.
     \u26a0\ufe0f Verglichen werden die Abstaende UNTEREINANDER, nicht gegen eine feste Zahl: wer
     spaeter alle Abstaende gemeinsam aendert, soll nicht aus Versehen rot werden. */
  t('Die Abstaende im Profil sind alle gleich', () => {
    const b = document.body, warGate = b.classList.contains('gate');
    b.classList.remove('gate');
    const sV = session;
    session = session || {username:'Pruef', access_token:'x', user:{id:'p1', email:'p@example.org'}};
    renderProfil();
    const kinder = [...app.children].filter(el => el.getBoundingClientRect().height > 4);
    const spalte = [];
    for (let i = 1; i < kinder.length; i++) {
      const oben = kinder[i-1].getBoundingClientRect().bottom;
      const unten = kinder[i].getBoundingClientRect().top;
      spalte.push(Math.round(unten - oben));
    }
    session = sV;
    if (warGate) b.classList.add('gate');
    if (spalte.length < 3) return 'nur ' + spalte.length + ' Spalten messbar - zu wenig fuer die Aussage';
    const kleinste = Math.min(...spalte), groesste = Math.max(...spalte);
    return (groesste - kleinste <= 2)
      || ('ungleich: ' + spalte.join(' / ') + ' px');
  });

  t('Brock steht im Profil nur einmal', () => {
    renderProfil();
    const brocks = [...document.querySelectorAll('#app img')]
      .filter(i => /brock/i.test(i.getAttribute('src') || ''));
    return brocks.length === 1 || 'Brock steht ' + brocks.length + ' mal da';
  });
  t('Name und Rang stehen in derselben Karte', () => {
    const sV = session;
    session = {username:'Karl', access_token:'x', user:{id:'p1', email:'k@example.org'}};
    renderProfil();
    const karte = document.querySelector('#app .rankcard');
    const txt = karte ? karte.textContent : '';
    session = sV;
    if (!karte) return 'keine Rang-Karte im Profil';
    if (txt.indexOf('Karl') < 0) return 'der Name steht nicht in der Karte';
    return txt.indexOf(equippedRank().name) >= 0 || 'der Rang steht nicht in derselben Karte';
  });
  /* \U0001f534 Die Gegenrichtung, und der Grund, warum der Name als Parameter kommt statt als
     zweite Bauform: dieselbe Karte wird auf der Startseite und in der Rang-Leiter
     gezeichnet. Ohne diese Pruefung koennte die Profil-Fassung dort still mit durchschlagen
     -- ein 72-px-Brock und ein leerer Name mitten auf der Startseite. */
  t('Ohne Namen bleibt die Rang-Karte, wie sie war', () => {
    const h = rankCardHTML();
    if (h.indexOf('>Rang<') < 0) return 'die Beschriftung "Rang" fehlt';
    if (h.indexOf('width:56px') < 0) return 'Brock hat nicht mehr seine 56 px';
    return h.indexOf('72px') < 0 || 'die Profil-Groesse schlaegt durch';
  });

  /* ============ Neue Fassung laedt von selbst (11.09.2026) ============
     Karls Ansage: "Und wenn die App eh einmal im lade screen ist und es eine neue Fassung
     gab kann sie dann nicht einfach automatisch reingeladen werden"
     \u26a0\ufe0f Geprueft wird die ENTSCHEIDUNG, nicht das Neuladen: der
     Service-Worker-Block laeuft im Pruefrahmen nie (die Seite kommt ueber `file://`). */
  t('Auf dem Ladeschirm laedt die neue Fassung von selbst', () => {
    return fassungDarfVonSelbst(true, 'home', true, true, false) === true
      || 'auf dem Ladeschirm wird immer noch gefragt';
  });
  t('Am Anmeldeschirm laedt sie auch von selbst', () => {
    return fassungDarfVonSelbst(true, 'home', false, false, false) === true
      || 'am Anmeldeschirm wird immer noch gefragt';
  });
  /* \u26a0\ufe0f Wer angemeldet und drin ist, wird weiter GEFRAGT. Das ist der ganze Grund, warum
     es die Leiste ueberhaupt gibt: ein Neuladen reisst weg, was gerade eingetippt ist. */
  t('Wer angemeldet und drin ist, wird gefragt statt ueberrumpelt', () => {
    return fassungDarfVonSelbst(true, 'home', false, true, false) === false
      || 'laedt mitten im Betrieb einfach neu';
  });
  /* \U0001f534 Der Fall, an dem die bequeme Fassung Schaden anrichtet: am Anmeldeschirm stehen
     zwei Felder, E-Mail und Passwort. Wer die halbe Adresse getippt hat und mittendrin ein
     Neuladen bekommt, tippt sie noch einmal und weiss nicht, warum. */
  t('Getipptes verhindert das selbstaendige Laden', () => {
    const a = fassungDarfVonSelbst(true, 'home', true,  false, true);
    const b = fassungDarfVonSelbst(true, 'home', false, false, true);
    return (a === false && b === false) || ('Ladeschirm=' + a + ' Anmeldung=' + b);
  });
  t('Aus einer laufenden Einheit wird nie von selbst geladen', () => {
    return fassungDarfVonSelbst(true, 'workout', true, false, false) === false
      || 'laedt mitten im Training neu';
  });
  t('Ohne wartende Fassung passiert gar nichts', () => {
    return fassungDarfVonSelbst(false, 'home', true, false, false) === false
      || 'laedt ohne Anlass';
  });
  // Und das Teil darunter: was zaehlt ueberhaupt als "getippt"?
  t('Getippter Text wird wirklich gefunden', () => {
    const feld = document.createElement('input');
    feld.type = 'text'; document.body.appendChild(feld);
    feld.value = 'kar';
    const voll = etwasGetippt();
    feld.value = ''; feld.remove();
    return voll === true || 'der getippte Text wurde nicht bemerkt';
  });
  /* \u26a0\ufe0f Ein gesetzter Haken ist kein getippter Text. Zaehlte er mit, waere das
     selbstaendige Laden praktisch immer gesperrt, sobald irgendwo ein Schalter steht --
     die Funktion waere eingebaut und wirkungslos. */
  t('Ein Haken zaehlt nicht als getippter Text', () => {
    const vorher = etwasGetippt();
    const box = document.createElement('input');
    box.type = 'checkbox'; box.checked = true; document.body.appendChild(box);
    const nachher = etwasGetippt();
    box.remove();
    return nachher === vorher || 'ein Haken gilt als getippter Text';
  });
  /* \U0001f534 DIE Pruefung an dieser Aenderung, und sie schuetzt vor etwas Schlimmerem als
     dem Fehlen der Funktion: bliebe das Erkennen der neuen Fassung haengen, wuerde sich die
     App auf dem Ladeschirm ENDLOS neu laden. Kein Absturz, keine Meldung -- nur eine App,
     die ewig laedt und nicht mehr zu benutzen ist. */
  t('Zweimal hintereinander laedt die App nicht von selbst', () => {
    const jetzt = Date.now();
    let alt;
    try { alt = sessionStorage.getItem(SELBST_KEY); sessionStorage.removeItem(SELBST_KEY); }
    catch (e) { return 'kein Sitzungsspeicher im Pruefrahmen'; }
    const ersteMal  = selbstladenErlaubt(jetzt);
    selbstladenMerken(jetzt);
    const zweiteMal = selbstladenErlaubt(jetzt + 1000);
    const spaeter   = selbstladenErlaubt(jetzt + 61000);
    try { if (alt === null) sessionStorage.removeItem(SELBST_KEY);
          else sessionStorage.setItem(SELBST_KEY, alt); } catch (e) {}
    if (ersteMal !== true) return 'schon das erste Mal war verboten';
    if (zweiteMal !== false) return 'die Bremse greift nicht -- Endlosschleife moeglich';
    return spaeter === true || 'nach einer Minute bleibt es weiter verboten';
  });

  /* ============ Die rote Warnung an der Bestenliste (11.09.2026) ============
     Karls Meldung: "Warum ist jetzt niemand mehr auf dem Leaderboard mit der roten
     Nachricht darunter"

     \U0001f534 `bestenlisteZeileLoeschen()` gibt `false` fuer "nichts geloescht" zurueck, und
     das hat ZWEI Ursachen, die der Rueckgabewert nicht auseinanderhalten kann: die
     Loeschregel fehlt (Warnung richtig) -- oder es war schlicht nichts mehr da (alles in
     Ordnung). Bis heute galt beides als der erste Fall. **Sobald die Zeile einmal geloescht
     war, stand die Warnung bei JEDEM Abgleich da** und forderte Karl auf, ein SQL
     einzuspielen, das laengst gelaufen ist.
     \u26a0\ufe0f Eine falsche Arbeitsanweisung ist schlimmer als gar keine Antwort -- genau das
     steht seit dem 01.09.2026 als Begruendung an `bestenlisteHolen()` eine Funktion weiter. */
  /* ============ Der Fehlschlag beim Hochschreiben wird sichtbar (11.09.2026) ============
     Karls Meldung: "eigentlich sollten dort 3 Leute drauf stehen ich meine Freundin und
     mein Kollege" -- und nach dem Test auf einem zweiten Geraet: "Wenn ich die App dort
     oeffne ist das leaderboard leer".

     \U0001f534 Nachgemessen: die Tabelle ist da und lesbar, sie hat nur keine Zeilen. Das
     Hochschreiben scheitert also -- und bis heute erfuhr das NIEMAND: `bestenlisteSchieben()`
     gab `false` zurueck, und der Aufrufer warf den Wert weg. Auf dem Bildschirm stand
     "Noch niemand drin", als waere das ein normaler Zustand.
     \u26a0\ufe0f Diese Pruefungen halten fest, dass der Fehlschlag AUF DEM BILDSCHIRM landet.
     Ohne sie faellt die Anzeige beim naechsten Umbau still wieder heraus, und die App
     schweigt wieder -- dieselbe Bauform, die an einem Tag dreimal beinahe Schaden
     angerichtet hat. */
  const mitSchiebFehler = (f, admin, fn) => {
    const mF = bestenlisteSchiebFehler, mA = devAdmin, mV = view, mS = session, mB = bestenliste;
    session = session || {username:'Pruef', access_token:'x', user:{id:'p1', email:'p@example.org'}};
    bestenlisteSchiebFehler = f; devAdmin = admin; bestenliste = [];
    view = 'erfolge'; renderErfolge();
    const h = app.innerHTML;
    bestenlisteSchiebFehler = mF; devAdmin = mA; view = mV; session = mS; bestenliste = mB;
    return fn(h);
  };

  t('Ohne Fehlschlag steht dort nichts', () => {
    return mitSchiebFehler(null, false,
      h => !h.includes('konnte nicht in die Bestenliste geschrieben werden')
        || 'die Warnung steht ohne Anlass da');
  });

  /* \U0001f534 Und jetzt das FESTHALTEN selbst, nicht nur die Anzeige. Die fuenf Pruefungen
     darueber setzen `bestenlisteSchiebFehler` von Hand -- bliebe die Zuweisung in
     `bestenlisteSchieben()` aus, waeren sie alle gruen und die App trotzdem stumm. Das ist
     genau die Luecke, durch die dieser Fehler ueberhaupt drei Leute lang unbemerkt blieb.
     \u26a0\ufe0f `fetch` wird dafuer kurz ausgetauscht und im `finally` zurueckgegeben -- bliebe der
     Ersatz stehen, liefen alle spaeteren Pruefungen gegen eine Attrappe. */
  const mitFetch = async (antwort, vorlauf, fn) => {
    const mF = bestenlisteSchiebFehler, mS = session, mA = devAdmin, echtesFetch = window.fetch;
    devAdmin = false;
    session = { username:'Pruef', access_token:'x', expires_at: Date.now() + 3600e3,
                user:{ id:'p1', email:'p@example.org' } };
    bestenlisteSchiebFehler = vorlauf;
    window.fetch = antwort;
    /* ⚠️ Seit dem 13.09.2026 schiebt `bestenlisteSchieben` nur fuer den Besitzer des
       Geraetestands. Ohne diese Zeile hielt der neue Riegel die Pruefung auf, bevor sie
       ueberhaupt beim Server ankam -- rot aus dem richtigen Grund, aber am falschen Ort. */
    const mB = localStorage.getItem('gymlog:besitzer'); besitzerSetzen('p1');
    let ergebnis, gemerkt;
    try { ergebnis = await bestenlisteSchieben(); gemerkt = bestenlisteSchiebFehler; }
    finally { window.fetch = echtesFetch;
              bestenlisteSchiebFehler = mF; session = mS; devAdmin = mA;
              mB === null ? localStorage.removeItem('gymlog:besitzer') : localStorage.setItem('gymlog:besitzer', mB); }
    return fn(ergebnis, gemerkt);
  };

  await tA('Eine Absage vom Server wird wirklich festgehalten', async () => {
    return mitFetch(
      () => Promise.resolve({ ok:false, status:403,
              json: () => Promise.resolve({ message:'new row violates row-level security policy' }) }),
      null,
      (ergebnis, f) => {
        if (ergebnis !== false) return 'gibt ' + ergebnis + ' statt false zurueck';
        if (!f) return 'nichts festgehalten';
        if (f.status !== 403) return 'Status ' + f.status + ' statt 403';
        return /row-level security/.test(f.meldung) || 'Meldung: ' + f.meldung;
      });
  });
  /* \u26a0\ufe0f Die Gegenrichtung, und sie ist kein Beiwerk: gelingt das Schreiben, muss ein
     ALTER Fehler weg sein. Sonst bliebe die rote Karte stehen, nachdem das Problem behoben
     ist -- genau die Falle, die eine Fassung vorher bei der Admin-Warnung zugeschlagen hat. */
  await tA('Nach einem gelungenen Schreiben ist der alte Fehler weg', async () => {
    return mitFetch(
      () => Promise.resolve({ ok:true, status:201, json: () => Promise.resolve([]) }),
      { status:403, meldung:'von vorhin' },
      (ergebnis, f) => {
        if (ergebnis !== true) return 'gibt ' + ergebnis + ' statt true zurueck';
        return f === null || 'der alte Fehler steht noch da: ' + JSON.stringify(f);
      });
  });
  /* \U0001f534 HIER STAND EINE WAHRHEITSTAFEL zu `adminWarnungNoetig()` -- die Funktion gibt es
     seit dem 11.09.2026 abends nicht mehr, samt dem ganzen Sonderweg fuer Admins
     (Karls Ansage: alle sollen wieder in der Liste stehen).
     \u26a0\ufe0f An ihre Stelle tritt die Pruefung, auf die es jetzt ankommt: **ein Admin muss
     seine Zeile SCHREIBEN, nicht loeschen.** Geprueft wird mit ausgetauschtem `fetch`, damit
     die tatsaechlich abgeschickte Anfrage sichtbar ist -- ein Rueckgabewert `true` allein
     wuerde auch ein gelungenes LOESCHEN melden, und genau das soll es ja nicht mehr sein. */
  await tA('Auch als Admin wird die Zeile geschrieben statt geloescht', async () => {
    const mS = session, mA = devAdmin, mF = bestenlisteSchiebFehler, echtesFetch = window.fetch;
    const rufe = [];
    devAdmin = true;
    session = { username:'Pruef', access_token:'x', expires_at: Date.now() + 3600e3,
                user:{ id:'p1', email:'p@example.org' } };
    window.fetch = (url, opt) => {
      rufe.push({ url:String(url), methode:(opt && opt.method) || 'GET' });
      return Promise.resolve({ ok:true, status:201, json: () => Promise.resolve([]) });
    };
    let ergebnis;
    const mB = localStorage.getItem('gymlog:besitzer'); besitzerSetzen('p1');   // siehe mitFetch
    try { ergebnis = await bestenlisteSchieben(); }
    finally { window.fetch = echtesFetch; session = mS; devAdmin = mA;
              bestenlisteSchiebFehler = mF;
              mB === null ? localStorage.removeItem('gymlog:besitzer') : localStorage.setItem('gymlog:besitzer', mB); }
    if (ergebnis !== true) return 'gibt ' + ergebnis + ' statt true zurueck';
    const geloescht = rufe.filter(r => r.methode === 'DELETE');
    if (geloescht.length) return 'es wurde geloescht (' + geloescht.length + ' x DELETE)';
    const geschrieben = rufe.filter(r => r.methode === 'POST' && /gym_bestenliste/.test(r.url));
    return geschrieben.length === 1
      || 'POST auf gym_bestenliste: ' + geschrieben.length + ' (Anfragen gesamt: ' + rufe.length + ')';
  });



  t('Die Profil-Ansicht laesst sich zeichnen', () => {
    renderProfil();
    const txt = document.getElementById('app').textContent;
    return (txt.includes('Einheiten') && txt.includes('XP gesamt') && txt.includes('Level'))
      || 'Inhalt fehlt';
  });
  t('Das Profil zeigt den getragenen Rang', () => {
    renderProfil();
    const txt = document.getElementById('app').textContent;
    const rang = equippedRank();
    return txt.includes(rang.name) || 'Rang "' + rang.name + '" fehlt';
  });
  t('Das Profil zeigt die Zahl der Einheiten', () => {
    const merk = sessions;
    sessions = [{id:'a', date: Date.now(), planName:'X', entries:[], dur:0},
                {id:'b', date: Date.now(), planName:'Y', entries:[], dur:0}];
    renderProfil();
    const txt = document.getElementById('app').textContent;
    sessions = merk;
    return txt.includes('2') || 'die Zwei steht nicht da';
  });
  t('Der Profil-Reiter wird eingefaerbt, wenn man drin ist', () => {
    const merk = view; view = 'profil'; setNav();
    const an = document.querySelector('#nav button[data-nav="profil"]').classList.contains('on');
    view = merk; setNav();
    return an || 'bleibt grau';
  });
  /* \u2705 Die Rang-Leiter gehoert seit dem 11.09.2026 zum Profil und nicht mehr zu
     "Trainieren": man kommt jetzt auf ZWEI Wegen dorthin (Karte auf der Startseite,
     Karte im Profil), und bei "Trainieren" waere die Markierung auf einem davon falsch. */
  t('Die Rang-Ansicht markiert Profil, nicht Trainieren', () => {
    const merk = view; view = 'rang'; setNav();
    const an = [...document.querySelectorAll('#nav button.on')].map(b => b.dataset.nav);
    view = merk; setNav();
    return eq(an.join(','), 'profil');
  });
  /* \U0001f534 Der Konto-Kasten darf NICHT ins Profil wandern. Abmelden, Alles zuruecksetzen
     und Konto loeschen stehen seit dem 27.08.2026 in genau dieser Reihenfolge in den
     Einstellungen, weil Karl sie so angeordnet hat. Drei gefaehrliche Knoepfe an zwei
     Orten waeren schlimmer als ein duennes Profil -- und beim naechsten Ausbau des
     Profils waere es still passiert. */
  t('Abmelden, Zuruecksetzen und Loeschen stehen NICHT im Profil', () => {
    renderProfil();
    const h = document.getElementById('app').innerHTML;
    const drin = ['logout', 'resetall', 'delaccount']
      .filter(a => h.indexOf('data-act="' + a + '"') >= 0);
    return drin.length === 0 || 'im Profil gefunden: ' + drin.join(', ');
  });
  /* ================== Einstellungen gehoeren ins Profil (11.09.2026) ==================
     Karls Ansage: "Einstellungen muessen aufjedenfall bei Profil rein weil Einstellungen
     stehen nie allein." */
  t('Die Einstellungen sind vom Profil aus erreichbar', () => {
    renderProfil();
    const h = document.getElementById('app').innerHTML;
    return h.indexOf('data-nav="settings"') >= 0 || 'kein Weg in die Einstellungen';
  });
  /* \U0001f534 Die rote Zahl muss mit. Sie haengt sonst nur am Reiter unten -- wer im Profil
     steht und von dort in die Einstellungen geht, saehe ohne sie nicht, dass eine Antwort
     auf seine Meldung wartet. Dieselbe Bauform wie gestern bei der Leiste: eine
     Benachrichtigung, die es gibt und die niemand sieht.
     \u26a0\ufe0f Gemessen wird am Inhalt, nicht am Vorhandensein eines Elements: eine Zahl, die
     da ist, aber leer bleibt, waere genauso nutzlos. */
  t('Eine ungelesene Antwort steht auch im Profil', () => {
    localStorage.setItem(POST_KEY, JSON.stringify([{id:'a', antwort:'Hi', gelesen_am:null}]));
    renderProfil();
    const h = document.getElementById('app').innerHTML;
    localStorage.removeItem(POST_KEY);
    const schnitt = h.indexOf('data-nav="settings"');
    if (schnitt < 0) return 'die Einstellungen fehlen im Profil';
    return />1</.test(h.slice(schnitt)) || 'keine Zahl an der Einstellungen-Zeile';
  });
  t('Ohne offene Antwort steht keine Zahl im Profil', () => {
    localStorage.removeItem(POST_KEY);
    renderProfil();
    const h = document.getElementById('app').innerHTML;
    const schnitt = h.indexOf('data-nav="settings"');
    if (schnitt < 0) return 'die Einstellungen fehlen im Profil';
    return !/background:var\(--danger\)/.test(h.slice(schnitt)) || 'eine rote Zahl ohne Anlass';
  });
  /* \ud83d\udd01 01.12.2026 (v0.141): Der Verlauf haengt jetzt auch am Profil (\u201eAlle Einheiten", Karls Wahl
     \u201eProfil: letzte Einheiten"). Der Grund der alten Pruefung bleibt: der Zurueck-Pfeil darf nicht
     \u201eEinstellungen" sagen, wenn man aus dem Profil kam. Deshalb merkt sich histVon die Herkunft. */
  t('Aus dem Profil fuehrt der Verlauf zurueck ins Profil', () => {
    const merk = histVon;
    histVon = 'profil'; renderHistory(); const ausProfil = app.innerHTML;
    histVon = 'settings'; renderHistory(); const ausSet = app.innerHTML;
    histVon = merk;
    if (ausProfil.indexOf('data-nav="profil"') < 0) return 'der Pfeil fuehrt nicht ins Profil';
    return ausSet.indexOf('data-nav="settings"') >= 0 || 'aus den Einstellungen fuehrt er nicht mehr zurueck';
  });

  // Aufraeumen, damit die Reihenfolge der Pruefungen egal bleibt.
  t('Melde-Speicher laesst sich leeren', () => {
    localStorage.removeItem(MELD_KEY); localStorage.removeItem(POST_KEY);
    return eq(meldungenLesen().length, 0) && eq(postfachUngelesen(), 0);
  });

  // ================================================================ Push (23.08.2026)
  t('Der VAPID-Schluessel ist gesetzt und hat die richtige Laenge', () =>
    (typeof VAPID_PUB === 'string' && VAPID_PUB.length === 87) || `Laenge ${VAPID_PUB && VAPID_PUB.length}`);
  // ⚠️ base64url: '-' und '_' statt '+' und '/', ohne Auffuellen. atob() kennt das nicht -
  // ohne die Umrechnung wirft subscribe() einen nichtssagenden InvalidCharacterError.
  t('base64url wird zu Bytes umgerechnet', () => {
    const b = urlBase64ZuBytes(VAPID_PUB);
    return (b instanceof Uint8Array && b.length === 65) || `${b && b.length} Bytes`;
  });
  t('Der Schluessel faengt mit 0x04 an (unkomprimierter Punkt)', () =>
    eq(urlBase64ZuBytes(VAPID_PUB)[0], 4));
  t('pushMoeglich() sagt hier ehrlich nein oder ja', () =>
    typeof pushMoeglich() === 'boolean' || 'kein Wahrheitswert');

  // ================================================================ Uebungsliste (23.08.2026)
  t('Die Uebungsliste ist deutlich gewachsen', () =>
    EXLIB.length > 600 || `nur ${EXLIB.length}`);
  // ⚠️ Karls 80 muessen ALLE noch da sein - wger fehlen 14 davon, ein Austausch
  // haette sie verloren. Stichproben aus genau diesen 14.
  t('Karls eigene Uebungen sind nicht verschwunden', () => {
    const muss = ['SZ-Curls','Scott-Curls (Preacher)','Bulgarian Split Squat','Step-Ups',
                  'Ab-Wheel Rollout','Sprints','Kabel-Fliegende','Dips (Brust)'];
    const da = new Set(EXLIB.map(x=>x.name));
    const fehlt = muss.filter(n=>!da.has(n));
    return fehlt.length===0 || 'fehlt: '+fehlt.join(', ');
  });
  t('Karls Uebungen stehen weiterhin zuerst', () =>
    eq(EXLIB[0].name, 'Bankdruecken'.replace('ue','ü')));
  t('Keine doppelten Uebungsnamen', () => {
    const zaehler = {};
    EXLIB.forEach(x=>{ const k=x.name.toLowerCase().replace(/[^a-z0-9äöüß]/g,''); zaehler[k]=(zaehler[k]||0)+1; });
    const doppelt = Object.entries(zaehler).filter(([,n])=>n>1).map(([k])=>k);
    return doppelt.length===0 || `${doppelt.length}x doppelt, z.B. ${doppelt.slice(0,3).join(', ')}`;
  });
  t('Jede Uebung hat Name, Icon und Wiederholungen', () => {
    const ok = ['press','pull','shoulder','dumbbell','legs','core','cardio'];
    for (const x of EXLIB) {
      if (!x.name || typeof x.name !== 'string') return 'Name fehlt';
      if (!ok.includes(x.icon)) return `unbekanntes Icon "${x.icon}" bei ${x.name}`;
      if (!(x.reps >= 1)) return `reps fehlt bei ${x.name}`;
    }
    return true;
  });
  t('Die Suche findet eine wger-Uebung', () => {
    const q = 'bauchcrunch';
    return EXLIB.some(x=>x.name.toLowerCase().includes(q)) || 'nicht gefunden';
  });


  // ================================================================ Ladebildschirm
  // ⚠️ Die zwei Uhren duerfen sich nicht ueberholen: laege die Mindestzeit ueber der
  // Hoechstzeit, raeumte die Hoechstzeit den Schirm weg, waehrend die Mindestzeit ihn
  // noch haelt. Bei angel-log steht dieselbe Pruefung aus demselben Grund.
  t('Splash: Mindestzeit liegt unter der Hoechstzeit', () =>
    (SPLASH_MINDESTENS < SPLASH_HOECHSTENS) || `${SPLASH_MINDESTENS} >= ${SPLASH_HOECHSTENS}`);
  t('Splash: Mindestzeit ist lang genug zum Sehen', () =>
    SPLASH_MINDESTENS >= 1000 || `nur ${SPLASH_MINDESTENS} ms`);




  // ================================================================ NEU: Serie (Trainings-Teil)
  const MO = ts => wochenStart(ts);
  const vorWochen = n => { const d = new Date(MO(Date.now())); d.setDate(d.getDate() - 7*n); return d.getTime(); };


  // ⚠️ Karls Meldung 29.08.2026: „in Erfolge steht 30 Wiegen, das ist doch kein Deutsch."
  // Stimmt -- `Wiegen` als zaehlbare Mehrzahl gibt es nicht, eine Wiege ist ein Kinderbett.
  t('Kein Erfolg heisst mehr "Wiegen"', () => {
    const schlecht = ERFOLGE.filter(e => /\bWiegen\b/.test(e.name));
    return schlecht.length === 0 || schlecht.map(e => e.name).join(', ');
  });

  /* 🔴 Die Pruefung, die es wirklich wert ist: was VERLAESST das Geraet.
     Am 24.08. gab `email_for_username` E-Mail-Adressen heraus. Eine Bestenliste ist genau
     dieselbe Bauform -- etwas ueber andere Leute, fuer alle lesbar. Hier wird deshalb der
     Rumpf der Anfrage gepreuft, nicht die Anzeige. */
  t('Hochgeschickt werden nur Name, XP und Zeitpunkt', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf('async function bestenlisteSchieben');
    if (i < 0) return 'bestenlisteSchieben fehlt';
    /* 🔴 11.09.2026: hier stand `q.slice(i, i + 1200)` -- ein FESTES Fenster von 1200
       Zeichen ab dem Funktionsanfang. Am selben Abend kam ein laengerer Kommentar in die
       Funktion, und `const name = ... .split('@')[0]` rutschte hinter Zeichen 1200: die
       Pruefung meldete einen Datenschutz-Fehler, den es nicht gab.
       ⚠️ Und die andere Richtung ist die gefaehrlichere: etwas Verbotenes, das hinter
       Zeichen 1200 steht, haette sie ebenso wenig gesehen -- **stillschweigend gruen.**
       ➡️ Gelesen wird jetzt der echte Rumpf bis zur schliessenden Klammer am Zeilenanfang.
       ⚠️ `fromCharCode(10)` statt einem Zeilenumbruch-Escape: dieser Text geht durch
       mehrere Schichten (Python schreibt ihn, der Browser liest ihn), und genau dabei ist
       er beim ersten Versuch zu einem ECHTEN Umbruch geworden -- die Zeichenkette war
       mitten entzwei und der ganze Pruefstand lief nicht mehr an (0 ok, 1 fehlgeschlagen). */
    const j = q.indexOf(String.fromCharCode(10) + '}', i);
    const rumpf = q.slice(i, j < 0 ? i + 2000 : j);
    const verboten = ['session.user.email,', 'profile.weights', 'sessions', 'appDataBlob'];
    const drin = verboten.filter(w => rumpf.indexOf(w) >= 0);
    if (drin.length) return 'im Rumpf steht: ' + drin.join(', ');
    // Der Name wird aus der E-Mail abgeleitet, wenn kein Benutzername da ist -- dann aber
    // nur der Teil VOR dem @. Ohne dieses split stuende die ganze Adresse in der Liste.
    return rumpf.indexOf("split('@')[0]") >= 0
      || 'ohne split am @ koennte die volle E-Mail-Adresse in der Bestenliste landen';
  });
  // ⚠️ Gelesen werden duerfen auch nur diese Spalten -- ein `select=*` wuerde spaeter jede
  // neue Spalte automatisch mit herausgeben.
  t('Gelesen wird mit ausdruecklicher Spaltenliste, nicht mit select=*', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf('gym_bestenliste?select=');
    if (i < 0) return 'kein select auf gym_bestenliste';
    const zeile = q.slice(i, i + 120);
    if (zeile.indexOf('select=*') >= 0) return 'select=* statt Spaltenliste';
    return zeile.indexOf('limit=10') >= 0 || 'kein limit=10 -- Karl wollte die Top 10';
  });

  // 🔴 Und die Gegenprobe zur Gegenprobe: die Serie darf nicht ueberall verschwunden sein.
  // Karl hat „auf der Startseite" gesagt -- das Jahresraster im Verlauf zeigt sie weiter.
  t('Im Verlauf gibt es das Jahresraster weiterhin', () => {
    const sesV = sessions, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    sessions = [0,1,2].map(n => ({date: vorWochen(n) + 864e5, entries: []}));
    view = 'history'; render();
    const h = app.innerHTML;
    sessions = sesV; session = sV; view = 'home'; render();
    return h.length > 200 || 'Verlauf ist leer';
  });

  t('Wochenstart ist immer ein Montag', () => {
    for (let i = 0; i < 14; i++) {
      const d = new Date(wochenStart(Date.now() - i*864e5));
      if (d.getDay() !== 1) return 'Tag ' + i + ' ergibt ' + d.getDay();
    }
    return true;
  });
  t('Wochenstart liegt nie in der Zukunft', () => {
    for (let i = 0; i < 14; i++) {
      const ts = Date.now() - i*864e5;
      if (wochenStart(ts) > ts) return 'bei Tag ' + i;
    }
    return true;
  });


  // ---- Die Ansicht muss auch wirklich bauen ----
  // ⚠️ Die Pruefungen oben pruefen Rechnerei. Ein Tippfehler in der Vorlage faellt
  // dort NICHT auf — er fliegt erst, wenn jemand den Reiter oeffnet.
  // ⚠️ Ruhetag erzwingen. Das Eiweissziel haengt seit dem 22.08.2026 am Trainingstag —
  // ohne das waere unten "von 144 g" eine Pruefung, die je nach WOCHENTAG durchfaellt.
  // Eine Pruefung, die montags rot ist und dienstags gruen, ist schlimmer als keine.
  plans = []; sessions = [];

  /* 🔴 Die neun Brock-Bilder haben verschiedene Seitenverhaeltnisse (189x256 bis 256x224).
     Ohne feste Hoehe war Brock je nach Rang 56 bis 87 px hoch -- 55 % Unterschied, und die
     Karte sprang beim Rangwechsel. Geprueft wird, dass Breite UND Hoehe gesetzt sind. */
  t('Brock hat eine feste Box, unabhaengig vom Rang', () => {
    const a = monster(64, '', RANKS[0]);
    const b = monster(64, '', RANKS[RANKS.length-1]);
    const d = document.createElement('div');
    for(const html of [a, b]){
      d.innerHTML = html;
      const img = d.querySelector('img');
      const st = img.getAttribute('style') || '';
      if(!/width:64px/.test(st) || !/height:64px/.test(st)) return 'keine feste Box: ' + st;
      if(!/object-fit:contain/.test(st)) return 'kein object-fit:contain: ' + st;
      if(!img.getAttribute('height')) return 'das height-Attribut fehlt (Layout ruckt beim Laden)';
    }
    return true;
  });
  /* ⚠️ `contain`, nicht `cover`: `cover` fuellt die Box und schneidet dafuer ab -- bei
     einer Figur mit Kopf und Fuessen waere genau das der Schaden. */
  t('Brock wird nicht beschnitten', () => {
    const st = (monster(64, '', RANKS[0]).match(/style="([^"]*)"/) || [])[1] || '';
    return st.indexOf('object-fit:cover') < 0 || 'cover schneidet die Figur an';
  });

  /* ---- Zurueck-Pfeile (03.09.2026, Karls Ansage) ----
     „replace all small text-based back links, use a back-arrow icon only, increase the
     tap target." Geprueft wird an der Quelle, weil die acht Stellen ueber die ganze App
     verteilt sind und nicht alle in einer Ansicht zu bauen waeren. */
  t('Kein Zurueck-Link traegt mehr Text', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    /* Gesucht wird das alte Muster: ein Chevron mit Wort dahinter im HTML. In den
       Kommentaren steht es noch (dort wird der Umbau erklaert) -- deshalb nur dort,
       wo auch ein button-Tag steht. */
    const treffer = q.split('<button').filter(x => /^[^>]*class="link"[^>]*>\s*‹/.test(x));
    return treffer.length === 0 || treffer.length + ' Textlinks stehen noch da';
  });
  t('Der Zurueck-Pfeil hat eine Trefferflaeche von 44 px', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf('.zurueck{');
    if(i < 0) return 'kein CSS fuer den Zurueck-Pfeil';
    const m = q.slice(i, i + 200).match(/width:(\d+)px/);
    if(!m) return 'keine Breite gefunden';
    return (+m[1]) >= 44 || 'nur ' + m[1] + ' px';
  });


  // ================================================ Ernaehrungs-Assistent (22.08.2026)
  // Karls Ansage: "wenn man darauf klickt wird beim aller ersten mal auch eine
  // einstellung/tutorial gemacht. dh wielange will man drannbleiben und was ist das ziel etc."
  const KOB_SICHER = JSON.stringify(profile.kcal || {});

  /* 🔴 21.09.2026, Karls Ansage: „Die Tutorials da kannst du über all das so machen das
     Weiter und Zurück auf der gleichen Höhe bleiben" — also AUCH im Trainings-Assistenten,
     nicht nur beim Essen. Dieselbe Messung wie unten, anderer Assistent. */
  t('Trainings-Assistent: Zurueck/Weiter stehen gleich hoch', () => {
    startOnboard();
    obDraft.erfahrung = 'mittel'; obDraft.days = [1,3,5];
    const hoehen = [];
    for(const s of [1, 2, 3, 4]){
      obStep = s; renderOnboard();
      const nav = app.querySelector('.kob-nav');
      if(!nav) return 'Schritt ' + s + ' hat keine Navigationsleiste';
      hoehen.push({s, y: Math.round(nav.getBoundingClientRect().top + window.scrollY)});
    }
    const min = Math.min(...hoehen.map(x=>x.y)), max = Math.max(...hoehen.map(x=>x.y));
    return (max - min) <= 2 ? true
      : 'springt um ' + (max-min) + ' px: ' + hoehen.map(x=>'S'+x.s+'='+x.y).join(' ');
  });
  t('Trainings-Assistent klebt nicht am Fenster', () => {
    startOnboard(); obStep = 2; renderOnboard();
    const nav = app.querySelector('.kob-nav');
    if(!nav) return 'keine Leiste';
    const pos = getComputedStyle(nav).position;
    return (pos !== 'fixed' && pos !== 'sticky') ? true : 'position: ' + pos;
  });

  t('Trainings-Assistent: Leiste auch nicht in der Kachel', () => {
    startOnboard();
    obDraft.erfahrung = 'mittel'; obDraft.days = [1,3,5];
    const drin = [];
    for(const s of [1, 2, 3, 4]){
      obStep = s; renderOnboard();
      const nav = app.querySelector('.kob-nav');
      if(nav && nav.closest('.card')) drin.push(s);
    }
    return drin.length === 0 ? true : 'Schritt ' + drin.join(',') + ' hat sie in der Karte';
  });



  /* 🔴 „Essen per Foto ändern zu Essen per KI tracken" — an ALLEN Stellen, nicht an einer.
     ⚠️ Das ist die Pruefrichtung, die am 20.09. bei der Schluesselliste gefehlt hat:
     nicht „steht der neue Text irgendwo", sondern „ist der alte ueberall weg". */
  /* ⚠️ `renderSettings()` liest `session.username`. Im Prueframen ist niemand angemeldet,
     deshalb wird hier eine Sitzung vorgetaeuscht und danach wieder zurueckgesetzt --
     genauso wie beim Widget-Block weiter oben. */
  const einstellungenHTML = () => {
    const v = view, seV = session;
    session = {user:{id:'test', username:'karl'}, expires_at: Date.now()+3600e3, access_token:'x'};
    view = 'settings'; renderSettings();
    const h = app.innerHTML;
    view = v; session = seV;
    return h;
  };
  t('System bleibt als Design waehlbar', () => {
    const h = einstellungenHTML();
    return /data-theme="system"/.test(h) ? true : 'System fehlt in der Kachelwand';
  });

  kobErzwingen = false; kobDraft = null;
  profile.kcal = JSON.parse(KOB_SICHER);


  profile.kcal = JSON.parse(KCAL_VORHER); profile.weights = JSON.parse(GEW_VORHER);





  // ================================================ Schritte (22.08. / 10.09.2026)
  // Karls Ansage vom 22.08.2026 war: "soll mit der health app verbunden werden koennen um
  // schritte zutracken und die einrechnet." Daraus wurde ein Schalter, der den Grundumsatz
  // von kg x 30 auf x 26 senkte und jeden Schritt obendrauf rechnete, gefuettert von einem
  // Kurzbefehl ueber `?schritte=`.
  //
  // 🔴 Am 10.09.2026 hat Karl das umgedreht: "Schritte Feature nur als manuellen
  // Feature reinnehmen ... die sollen aber aus allen Rechnungen rausgehalten werden."
  //
  // ⚠️ Dieser Block ist deshalb nicht geloescht, sondern UMGEDREHT. Vier Pruefungen hier
  // haben frueher verlangt, dass die Schritte mitrechnen -- jetzt verlangen sie, dass sie es
  // nicht tun. Dieselbe Stelle, andere Aussage. Waeren sie geloescht worden, koennte die alte
  // Rechnung stillschweigend zurueckkommen, ohne dass irgendwo etwas rot wird.
  const SCH_SICHER = JSON.stringify(profile.kcal || {});
  const startseiteBauen = () => {
    const s0 = session, v = view;
    session = session || {username:'Pruef', access_token:'x', user:{id:'p1', email:'pruef@example.org'}};
    view = 'home'; renderHome();
    session = s0; view = v;
  };
  const schFrisch = () => {
    profile.kcal = {goal:2000, art:'abnehmen', setup:true, steps:[], foods:[], meals:[]};
    profile.weights = [{date:Date.now(), kg:80}];
  };

  // ⚠️ Bleibt aus dem Kurzbefehl-Zeitalter, und zwar zu Recht: `setzeSchritte()`
  // ueberschreibt den Tag. Von Hand ist das die Korrektur eines Vertippers.
  t('Ein zweiter Eintrag ueberschreibt, statt zu addieren', () => {
    schFrisch();
    setzeSchritte(4000); setzeSchritte(9000); setzeSchritte(9000);
    return (schritteAmTag(Date.now()) === 9000 && schrittListe().length === 1)
           || (schritteAmTag(Date.now()) + ' / ' + schrittListe().length);
  });
  /* ⚠️ Was diese Pruefung NICHT kann, ausdruecklich: den Umstelltag messen. Dafuer
     muesste sie die Uhr des Browsers stellen, und das kann sie nicht. Sie faengt den
     groben Bruch (gestern ist nicht der Vortag), nicht den Sonderfall zweimal im Jahr.
     🔴 Der Sonderfall war am 11.09.2026 echt: der Abzug von 864e5 ms landete an einem
     23-Stunden-Tag um 00:30 auf VORGESTERN. Behoben durch Rechnen im Kalender. */
  t('Gestern ist der Kalendertag vor heute', () => {
    const g = new Date(gesternTs()), h = new Date();
    const einTag = new Date(h.getFullYear(), h.getMonth(), h.getDate());
    einTag.setDate(einTag.getDate() - 1);
    return (g.getFullYear() === einTag.getFullYear()
            && g.getMonth() === einTag.getMonth()
            && g.getDate() === einTag.getDate())
           || ('gestern steht auf ' + g.toISOString().slice(0,10));
  });
  t('Gestern und heute stehen getrennt', () => {
    schFrisch();
    setzeSchritte(7000, gesternTs());
    setzeSchritte(3000);
    return (schritteAmTag(Date.now()) === 3000 && schritteGestern() === 7000
            && schrittListe().length === 2) || 'Tage vermischt';
  });
  t('Unsinnige Werte werden abgewiesen', () => {
    schFrisch(); setzeSchritte(5000);
    const a = setzeSchritte(-5), b = setzeSchritte(999999), c = setzeSchritte('abc');
    return (!a && !b && !c && schritteAmTag(Date.now()) === 5000) || 'etwas ist durchgerutscht';
  });

  // ---- Das Widget auf der Startseite (10.09.2026) ----
  t('Auf der Startseite steht ein Feld fuer die Schritte von gestern', () => {
    schFrisch(); startseiteBauen();
    const feld = document.getElementById('schrittGestern');
    const knopf = document.querySelector('[data-act="schritt:gestern"]');
    return (!!feld && !!knopf) || ('Feld ' + !!feld + ', Knopf ' + !!knopf);
  });
  /* 🔴 Die eigentliche Gegenprobe, und der Grund, warum es diese Pruefung gibt: das Feld
     heisst "gestern". Traegt es in Wahrheit auf HEUTE ein, faellt das niemandem auf -- die
     Zahl steht ja da. Erst am naechsten Tag stuende sie am falschen Datum, und dann weiss
     keiner mehr, woher sie kam. */
  t('Das Feld traegt auf GESTERN ein, nicht auf heute', () => {
    schFrisch(); startseiteBauen();
    document.getElementById('schrittGestern').value = '7321';
    document.querySelector('[data-act="schritt:gestern"]').click();
    if (schritteGestern() !== 7321) return 'gestern steht auf ' + schritteGestern();
    if (schritteAmTag(Date.now()) !== 0) return 'heute wurde mitbeschrieben: ' + schritteAmTag(Date.now());
    return schrittListe().length === 1 || 'Eintraege: ' + schrittListe().length;
  });
  /* 11.09.2026 UMGEZOGEN, und der Umzug ist selbst der Befund: diese Pruefung stellte
     sich auf die Startseite und trug VORHER 5000 Schritte ein -- genau dann ist die Karte
     dort seit heute weg (Karls Ansage: "muss verschwinden sobald man sie eingetragen hat").
     Sie lief prompt auf `getElementById(...) is null`.
     \U0001f534 Die Frage, die sie stellt, bleibt dieselbe und ist die wichtigere von beiden:
     ein leeres Feld darf einen bestehenden Wert NICHT loeschen. `setzeSchritte()`
     ueberschreibt den Tag, und eine 0 aus einem leeren Feld waere ein stiller Verlust.
     Gefragt wird jetzt dort, wo das Feld nach dem Eintragen steht: auf der Kalorien-Seite. */
  t('Ein leeres Feld traegt nichts ein', () => {
    schFrisch(); setzeSchritte(5000, gesternTs());
    const v = view; view = 'koerper'; renderKoerper();
    const feld = document.getElementById('schrittGestern');
    if (!feld) { view = v; return 'kein Feld auf der Kalorien-Seite'; }
    feld.value = '';
    document.querySelector('[data-act="schritt:gestern"]').click();
    view = v;
    return schritteGestern() === 5000 || 'der alte Wert ist weg: ' + schritteGestern();
  });

  // ================== Die Erinnerung verschwindet und ist abschaltbar (11.09.2026)
  /* Karls Ansage: "Schritte gestern muss verschwinden sobald man sie eingetragen hat und
     man muss es genau wie die anderen 2 Widgets auf der Startseite entfernen koennen." */
  t('Solange nichts eingetragen ist, steht die Schritt-Erinnerung da', () => {
    schFrisch(); startseiteBauen();
    return app.innerHTML.includes('Schritte gestern') || 'die Erinnerung fehlt';
  });
  t('Nach dem Eintragen ist die Schritt-Erinnerung weg', () => {
    schFrisch(); setzeSchritte(8000, gesternTs()); startseiteBauen();
    return !app.innerHTML.includes('Schritte gestern') || 'die Karte steht trotz Eintrag noch da';
  });
  /* \U0001f534 Der Fall, an dem eine naheliegende Fassung still falsch gewesen waere:
     `schritteAmTag()` gibt 0 zurueck, wenn NICHTS dasteht -- und ebenso, wenn eine 0
     dasteht. Mit `if(!schritteGestern())` bliebe die Erinnerung fuer jemanden, der gestern
     wirklich nicht gelaufen ist, fuer immer stehen: eine Aufforderung, der er nachkommt,
     ohne dass sie je verschwindet. Deshalb fragt der Code nach dem EINTRAG, nicht der Zahl. */
  t('Eine eingetragene Null zaehlt als eingetragen', () => {
    schFrisch(); setzeSchritte(0, gesternTs());
    if (!schritteGesternEingetragen()) return 'die Null gilt nicht als Eintrag';
    startseiteBauen();
    return !app.innerHTML.includes('Schritte gestern') || 'die Karte steht trotz eingetragener Null';
  });
  // Nur GESTERN zaehlt. Wer heute schon Schritte stehen hat, ist die Erinnerung nicht los.
  t('Ein Eintrag von heute raeumt die Erinnerung fuer gestern nicht weg', () => {
    schFrisch(); setzeSchritte(9000);                  // heute
    startseiteBauen();
    return app.innerHTML.includes('Schritte gestern') || 'die Karte fehlt, obwohl gestern offen ist';
  });
  /* \U0001f534 Der Einbau, nicht nur das Teil: der Schalter in den Einstellungen muss die
     Karte auf der Startseite wirklich verschwinden lassen. Mit echtem Klick, nicht
     durch Setzen der Variablen. */
  t('Der Schalter nimmt die Schritt-Erinnerung von der Startseite', () => {
    const eV = profile.erinnerungen, sV = session;
    session = {user:{id:'test'}, expires_at: Date.now()+3600e3, access_token:'x'};
    schFrisch();
    profile.erinnerungen = {wiegen:true, essen:true, schritte:true, ts:0};
    view = 'settings'; render();
    const knopf = document.querySelector('[data-act="erinn:schritte:aus"]');
    if (!knopf) { profile.erinnerungen = eV; session = sV; return 'kein Schalter in den Einstellungen'; }
    knopf.click();
    const nachAus = erinnerungAn('schritte');
    startseiteBauen();
    const h = app.innerHTML;
    profile.erinnerungen = eV; session = sV; view = 'home';
    if (nachAus !== false) return 'der Schalter hat nichts umgestellt';
    return !h.includes('Schritte gestern') || 'die Karte steht trotz ausgeschaltetem Schalter';
  });

  // ---------------- Der feste Platz auf der Kalorien-Seite ----------------
  /* \U0001f534 DER Grund, warum es diese drei Pruefungen gibt. Die Karte auf der Startseite
     war bis zum 11.09.2026 der EINZIGE Ort in der ganzen App, an dem eine Schrittzahl
     eingetragen oder korrigiert werden konnte. Haette sie nach dem Eintragen nur noch
     aufgehoert zu erscheinen, waere ein Zahlendreher unumkehrbar gewesen -- 84.320 statt
     8.432, und kein Weg zurueck. Fiele dieser Platz wieder weg, waere das sofort wieder so,
     und niemandem fiele es auf: eingetragen wird ja weiterhin. */
  t('Die Schritte lassen sich nach dem Eintragen noch aendern', () => {
    schFrisch(); setzeSchritte(84320, gesternTs());
    const v = view; view = 'koerper'; renderKoerper();
    const feld = document.getElementById('schrittGestern');
    const knopf = document.querySelector('[data-act="schritt:gestern"]');
    if (!feld || !knopf) { view = v; return 'Feld ' + !!feld + ', Knopf ' + !!knopf; }
    feld.value = '8432';
    knopf.click();
    const jetzt = schritteGestern();
    view = v;
    if (jetzt !== 8432) return 'der Wert steht auf ' + jetzt;
    return schrittListe().length === 1 || 'es sind ' + schrittListe().length + ' Eintraege';
  });
  t('Die Karte auf der Kalorien-Seite zeigt GESTERN, nicht heute', () => {
    schFrisch(); setzeSchritte(8432); setzeSchritte(1234, gesternTs());
    const v = view; view = 'koerper'; renderKoerper(); const h = app.innerHTML; view = v;
    const schnitt = h.indexOf('Schritte gestern');
    if (schnitt < 0) return 'die Karte fehlt';
    /* 🔴 GEFUNDEN AM 12.09.2026: hier stand `h.slice(schnitt)` -- also alles ab der Karte
       bis zum SEITENENDE, nicht die Karte. Gruen war das nur, weil unter der Karte nichts
       stand. Mit der Schritte-Kurve darunter stehen dort jetzt Zahlen, und die Pruefung
       meldete „die Karte zeigt die Zahl von heute", obwohl die Karte voellig richtig war.
       ⚠️ **Eine Pruefung, die mehr liest, als ihr Name sagt, ist nicht strenger, sondern
       unzuverlaessig** -- sie geht rot bei Dingen, die sie nie pruefen wollte, und waere
       bei einem echten Fehler daneben genauso rot. Man kann ihr dann in keine Richtung
       mehr glauben. Der Schnitt endet jetzt an der naechsten Ueberschrift. */
    const ende = h.indexOf('<h2', schnitt);
    const karte = ende < 0 ? h.slice(schnitt) : h.slice(schnitt, ende);
    if (karte.includes('8.432') || karte.includes('8432')) return 'die Karte zeigt die Zahl von heute';
    return karte.includes('1.234') || 'die Zahl von gestern steht nicht in der Karte';
  });
  /* \u26a0\ufe0f Der Satz ist keine Deko. Eine Zahl, die auf der Kalorien-Seite steht, sieht aus
     wie eine, die mitrechnet -- genau das war sie bis zum 10.09.2026 auch. */
  /* 16.09.2026 UMGEDREHT, nicht geloescht: seit Karls Ansage geben 10.000 Schritte 100 XP.
     Der alte Satz ("geht in keine Rechnung ein") waere jetzt falsch. Die Pruefung verlangt
     deshalb das NEUE Versprechen -- und ausdruecklich auch, dass die alte Pauschalaussage
     NICHT zurueckkommt. Geloescht waere hier eine Stelle ohne Wache, an der der falsche
     Satz stillschweigend wieder auftauchen koennte. */
  t('Die Karte sagt selbst, was Schritte bewirken', () => {
    schFrisch();
    const v = view; view = 'koerper'; renderKoerper(); const h = app.innerHTML; view = v;
    const schnitt = h.indexOf('Schritte gestern');
    if (schnitt < 0) return 'die Karte fehlt';
    // ⚠️ Derselbe Schnitt wie eine Pruefung hoeher, aus demselben Grund (12.09.2026).
    const ende = h.indexOf('<h2', schnitt);
    const karte = ende < 0 ? h.slice(schnitt) : h.slice(schnitt, ende);
    if (karte.includes('noch in XP')) return 'der alte Satz behauptet weiter, XP gaebe es nicht';
    // ➡️ v0.129: Essen ist raus -- der Satz zum Kalorienziel darf NICHT mehr dastehen.
    if (karte.includes('Kalorien')) return 'der Satz zum Kalorienziel steht noch da';
    // 01.12.2026 (v0.140): der Satz „Ab 10.000 Schritten gibt es 100 XP" ist auf Karls Ansage raus
    // („Deine ganzen kleinen Texte sollen weg"). Geprueft bleibt, dass die alten falschen Saetze nicht zurueckkommen.
    return true;
  });

  /* ================= Schritte geben XP (16.09.2026, Karls Ansage) =================
     „Schritte zaehlen ab jetzt in xp rein ein festes Ziel 10k Schritte am Tag gibt 100xp." */
  const schAufgFrisch = () => {
    schFrisch();
    profile.aufgaben = { tag: heuteKey(), fertig: {} };
    profile.xp = 0;
  };
  t('10.000 Schritte gestern geben 100 XP', () => {
    schAufgFrisch();
    setzeSchritte(10000, gesternTs());
    if (!schritteZielPruefen()) return 'die Aufgabe wurde nicht abgehakt';
    return eq(profile.xp, 100);
  });
  /* 🔴 Die Schwelle ist die halbe Ansage. Ohne diese Pruefung waere „ab 9.000 reicht auch"
     ein Fehler, den niemand bemerkt -- die 100 XP kaemen ja. */
  t('9.999 Schritte geben nichts', () => {
    schAufgFrisch();
    setzeSchritte(9999, gesternTs());
    if (schritteZielPruefen()) return 'unter der Schwelle wurde trotzdem abgehakt';
    return eq(profile.xp, 0);
  });
  /* 🔴 Der Tagesdeckel. Wer zweimal eintraegt (oder die App zweimal oeffnet), darf nicht
     zweimal 100 XP bekommen -- genau das war bei den anderen Aufgaben schon einmal Thema. */
  t('Zweimal am selben Tag gibt nur einmal 100 XP', () => {
    schAufgFrisch();
    setzeSchritte(12000, gesternTs());
    schritteZielPruefen();
    setzeSchritte(15000, gesternTs());
    if (schritteZielPruefen()) return 'der zweite Durchlauf hat nochmal gezahlt';
    return eq(profile.xp, 100);
  });
  /* 🔴 Gemeint ist GESTERN. Wer heute 10.000 laeuft und es eintraegt, hat die Aufgabe von
     morgen erfuellt, nicht die von heute -- sonst zaehlte eine halbe Wahrheit. */
  t('Schritte von heute loesen die Aufgabe nicht aus', () => {
    schAufgFrisch();
    setzeSchritte(20000, Date.now());
    if (schritteZielPruefen()) return 'die Schritte von heute haben gezahlt';
    return eq(profile.xp, 0);
  });
  t('Der Tagesdeckel aller Aufgaben ist 125 XP', () => eq(AUFGABEN_MAX, 125));
  /* 🔴 Der EINBAU, nicht nur das Teil. Alle Pruefungen darueber rufen `schritteZielPruefen()`
     selbst auf -- sie waeren gruen, auch wenn die App die Funktion nirgends benutzt und
     niemand je 100 XP bekaeme. Genau diese Luecke ist in diesem Projekt schon mehrfach
     aufgefallen (zuletzt bei „Kopieren legt die Nachricht in die Zwischenablage").
     ⚠️ ZWEI Aufrufstellen, und beide werden gebraucht:
       · beim Eintragen  -- wer die Zahl jetzt tippt, will die XP jetzt sehen
       · beim Start      -- wer gestern Abend eingetragen hat, loest heute nichts mehr aus */
  t('Die App prueft das Schritt-Ziel beim Eintragen UND beim Start', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const treffer = (q.match(/schritteZielPruefen\(\)/g) || []).length;
    if (treffer < 3) return 'schritteZielPruefen() steht nur ' + treffer + 'x im Quelltext (Definition + 2 Aufrufe erwartet)';
    if (q.indexOf("aufgabeErledigen('auf');\n  /*") < 0 && q.indexOf('schritteZielPruefen();') < 0)
      return 'der Aufruf beim Start fehlt';
    return q.indexOf('const gab = schritteZielPruefen();') >= 0
      || 'der Aufruf beim Eintragen fehlt';
  });

  /* ================= Level-Kurve erschwert (16.09.2026) =================
     Karls Ansage: „ich moechte nochmal allgemein die Level erschweren oder weniger xp
     ausschuetten your call". Gewaehlt: die Kurve. Die Zahlen sind ausgerechnet, nicht
     geschaetzt -- sie stehen hier, damit ein spaeterer Dreh an `xpLevelPlus()` auffaellt. */
  t('Gigachad (Level 50) kostet 89.850 XP', () => eq(xpForLevel(50), 89850));
  t('Level 10 kostet 2.700 XP', () => eq(xpForLevel(10), 2700));
  t('Level 25 kostet 18.600 XP', () => eq(xpForLevel(25), 18600));
  /* ⚠️ Die Kurve muss STEIGEN -- jedes Level teurer als das davor. Ein vertauschter
     Schwellenwert (l>=10 teurer als l>=25) waere sonst unsichtbar. */
  t('Die Level-Kurve steigt ueber alle Schwellen', () => {
    let vorher = 0;
    for (let l = 2; l <= 60; l++) {
      const kosten = xpForLevel(l) - xpForLevel(l - 1);
      if (kosten < vorher) return 'Level ' + l + ' ist billiger als das davor';
      vorher = kosten;
    }
    return true;
  });

  /* ================= XP-Kurve und Designs (16.09.2026, Karls Ansagen) =================
     „Und wir brauchen eine Kurve für xp Wachstum unter xp und die disings die man
     freigeschaltet hat sollen auch in den Einstellungen zusehen sein." */
  t('Der XP-Stand wird beim Speichern festgehalten', () => {
    const vV = profile.xpVerlauf, xV = profile.xp;
    profile.xpVerlauf = []; profile.xp = 500;
    xpStempeln();
    const n = profile.xpVerlauf.length, wert = n ? profile.xpVerlauf[0].xp : null;
    profile.xpVerlauf = vV; profile.xp = xV;
    return (n === 1 && wert === 500) || 'Eintraege=' + n + ' xp=' + wert;
  });
  /* 🔴 Ein Eintrag JE TAG, nicht je Speichervorgang. `save()` laeuft im Sekundentakt, wer
     hier anhaengt statt zu ueberschreiben, hat nach einem Training 200 Punkte fuer denselben
     Tag -- und die Kurve zeigte einen Tag als halbes Jahr. */
  t('Zweimal am selben Tag gibt einen Eintrag, nicht zwei', () => {
    const vV = profile.xpVerlauf, xV = profile.xp;
    profile.xpVerlauf = []; profile.xp = 100;
    xpStempeln();
    profile.xp = 250;
    xpStempeln();
    const n = profile.xpVerlauf.length, wert = n ? profile.xpVerlauf[n-1].xp : null;
    profile.xpVerlauf = vV; profile.xp = xV;
    return (n === 1 && wert === 250) || 'Eintraege=' + n + ' letzter=' + wert;
  });
  t('Ein neuer Tag legt einen zweiten Eintrag an', () => {
    const vV = profile.xpVerlauf, xV = profile.xp;
    profile.xpVerlauf = [{ date: Date.now() - 2*864e5, xp: 100 }];
    profile.xp = 300;
    xpStempeln();
    const n = profile.xpVerlauf.length;
    profile.xpVerlauf = vV; profile.xp = xV;
    return eq(n, 2);
  });
  /* 🔴 Der EINBAU: ohne den Aufruf in `save()` bliebe die Liste ewig leer und die Kurve
     zeigte fuer immer „braucht mindestens zwei Tage". Die Pruefungen darueber rufen
     `xpStempeln()` selbst und waeren trotzdem gruen. */
  t('save() haelt den XP-Stand selbst fest', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf('function save(){');
    if (i < 0) return 'save() nicht gefunden';
    return q.slice(i, i + 400).indexOf('xpStempeln()') >= 0
      || 'save() haelt den XP-Stand nicht fest';
  });
  /* ➡️ 16.09.2026 abends, Karls Ansage „die kurve soll einfach immer steigen sobald es xp
     gibt": zurueck auf den STAND je Tag (v0.119 zeigte kurz den Zuwachs). Die Tage stehen auf
     12:00, damit keine Pruefung davon abhaengt, um welche Uhrzeit der Pruefstand laeuft. */
  const xpTag = n => { const d = new Date(); d.setHours(12,0,0,0); d.setDate(d.getDate() - n); return d.getTime(); };
  const mitVerlauf = (liste, f) => { const vV = profile.xpVerlauf; profile.xpVerlauf = liste;
    try { return f(); } finally { profile.xpVerlauf = vV; } };
  t('Die Kurve zeigt den Stand je Tag', () => mitVerlauf(
    [{ date: xpTag(2), xp: 100 }, { date: xpTag(1), xp: 300 }, { date: xpTag(0), xp: 350 }],
    () => eq(xpStandProTag().map(x => x.xp).join(','), '100,300,350')));
  /* 🔴 Die Luecke. Ohne die Vortagesstaende verbaende die Linie zwei Tage schraeg und
     behauptete einen Anstieg an Tagen, an denen nichts dazukam. */
  t('Tage ohne Eintrag halten den Vortagesstand', () => mitVerlauf(
    [{ date: xpTag(3), xp: 100 }, { date: xpTag(0), xp: 400 }],
    () => eq(xpStandProTag().map(x => x.xp).join(','), '100,100,100,400')));
  /* 🔴 „immer steigen" -- woertlich. Sinkt der Stand (alte Einheit bearbeitet), bleibt die
     Linie oben. */
  t('Die Kurve faellt nie', () => mitVerlauf(
    [{ date: xpTag(2), xp: 500 }, { date: xpTag(1), xp: 490 }, { date: xpTag(0), xp: 600 }],
    () => eq(xpStandProTag().map(x => x.xp).join(','), '500,500,600')));
  // 01.12.2026 (v0.140): ohne zwei Tage steht gar nichts da statt eines Erklaersatzes.
  t('Mit nur einem Tag wird keine Kurve gezeichnet', () => mitVerlauf(
    [{ date: xpTag(0), xp: 10 }],
    () => !xpKurveHTML().includes('<svg') || 'die Kurve wird schon bei einem Tag gezeichnet'));
  t('Mit zwei Tagen zeichnet die Kurve den Stand', () => mitVerlauf(
    [{ date: xpTag(1), xp: 100 }, { date: xpTag(0), xp: 450 }],
    () => {
      const h = xpKurveHTML();
      if (h.indexOf('<svg') < 0) return 'es wird keine Kurve gezeichnet';
      if (!h.includes('+350 XP in 1 Tag')) return 'der Zuwachs steht nicht dabei';
      return h.includes('>450') || 'die Kurve zeigt nicht den Stand';
    }));
  /* 🔴 „unter xp" ist die Ansage, nicht „irgendwo auf der Seite". */
  // ⚠️ Seit v0.140 erscheint die Kurve erst ab zwei Tagen -- deshalb hier mit zwei Tagen Verlauf.
  t('Die XP-Kurve steht unter der Gesamt-XP-Zeile', () => mitVerlauf(
    [{ date: xpTag(1), xp: 100 }, { date: xpTag(0), xp: 450 }], () => {
    const v = view; view = 'rang'; renderRang(); const h = app.innerHTML; view = v;
    const xp = h.indexOf('Gesamt-XP'), kurve = h.indexOf('XP-Verlauf');
    if (xp < 0) return 'die Gesamt-XP-Zeile fehlt';
    if (kurve < 0) return 'die XP-Kurve fehlt auf der Rang-Seite';
    return kurve > xp || 'die Kurve steht ueber der XP-Zeile';
  }));
  /* ⚠️ `renderSettings()` liest `session.username` -- im Prueframen ist niemand angemeldet,
     und ohne Sitzung wirft es. Dieselbe Attrappe wie bei den Freundes-Pruefungen. */
  const beideSeiten = () => {
    const v = view, mSess = session;
    session = { username:'Karl', access_token:'x', user:{ id:'ich', email:'k@example.org' } };
    view = 'rang'; renderRang(); const rang = app.innerHTML;
    view = 'settings'; renderSettings(); const set = app.innerHTML;
    view = v; session = mSess;
    return { rang, set };
  };
  /* 🔁 01.12.2026 (v0.141): bis heute „AUCH in den Einstellungen" (16.09.), also an beiden Orten.
     Karls Wahl heute: „Designs in Einstellungen" -- die Rang-Seite zeigt nur noch Rang, Kurve und Leiter. */
  t('Die Designs stehen in den Einstellungen, nicht mehr auf der Rang-Seite', () => {
    const { rang, set } = beideSeiten();
    if (set.indexOf('theme-grid') < 0) return 'in den Einstellungen fehlen die Designs';
    return rang.indexOf('theme-grid') < 0 || 'auf der Rang-Seite stehen sie noch';
  });
  t('Die Einstellungen zeigen jedes Design', () => {
    const { set } = beideSeiten();
    for (const k in THEMES) if (set.indexOf(THEMES[k].label) < 0) return THEMES[k].label + ' fehlt in den Einstellungen';
    return true;
  });

  /* ================= Schritte-Kurve (12.09.2026) =================
     Karls Ansage: „Ich will eine Kurve fuer die Schritte so wie bei Gewicht."
     ⚠️ Die vier Zeitraum-Pruefungen der GEWICHTSkurve sind am 03.09.2026 mit der Sache
     geloescht worden und nie zurueckgekommen, obwohl die Sache zurueckkam. Der geteilte
     Filter `imFenster()` traegt jetzt BEIDE Kurven -- deshalb wird er hier gepruefte
     Grundlage und nicht noch einmal vergessen. */
  const schTage = n => Date.now() - n*864e5;
  const schSetzen = liste => { schFrisch(); profile.kcal.steps = liste.slice(); };

  t('Der Zeitraum-Filter schneidet nach Tagen', () => {
    const l = [{date:schTage(200), n:1000},{date:schTage(20), n:2000},{date:schTage(2), n:3000}];
    const zahl = id => imFenster(l, id).length;
    return (zahl('woche')===1 && zahl('monat')===2 && zahl('jahr')===3 && zahl('max')===3)
      || ['woche','monat','jahr','max'].map(id=>id+':'+zahl(id)).join(' ');
  });
  /* 🔴 Die Grenze zaehlt ab HEUTE, nicht ab dem letzten Eintrag -- dieselbe Regel wie
     beim Gewicht. Wer drei Monate nichts eingetragen hat, soll unter „1 Woche" eine
     LEERE Woche sehen und nicht die Woche von vor drei Monaten. */
  t('Ein leerer Zeitraum bleibt leer, statt zurueckzurutschen', () => {
    const l = [{date:schTage(90), n:8000},{date:schTage(88), n:9000}];
    return eq(imFenster(l, 'woche').length, 0);
  });
  t('Ein unbekannter Zeitraum faellt auf Max zurueck', () => {
    const l = [{date:schTage(400), n:1000},{date:schTage(1), n:2000}];
    return eq(imFenster(l, 'quatsch').length, 2);
  });
  t('schritteImFenster liest wirklich die Schritte', () => {
    schSetzen([{date:schTage(40), n:5000},{date:schTage(3), n:7000}]);
    const s = schritteImFenster('woche');
    return (s.length===1 && s[0].n===7000) || JSON.stringify(s);
  });
  /* ⚠️ Unsortierte Daten sind kein erfundener Fall: `blobsZusammen()` fuehrt zwei Geraete
     zusammen, und eine Kurve, deren Punkte zeitlich zurueckspringen, zeichnet Zickzack. */
  t('Die Schritt-Kurve bekommt ihre Punkte in Zeitfolge', () => {
    schSetzen([{date:schTage(2), n:3000},{date:schTage(9), n:1000},{date:schTage(5), n:2000}]);
    const d = schritteImFenster('max').map(x=>x.n).join(',');
    return eq(d, '1000,2000,3000');
  });

  t('Ab zwei Tagen steht die Schritt-Kurve im Koerper-Tab', () => {
    schSetzen([{date:schTage(4), n:6000},{date:schTage(1), n:9000}]);
    const v = view; view = 'koerper'; renderKoerper(); const h = app.innerHTML; view = v;
    const schnitt = h.indexOf('Schritte-Verlauf');
    if (schnitt < 0) return 'die Ueberschrift fehlt';
    if (!h.slice(schnitt).includes('chart-plot')) return 'die Kurve fehlt';
    return h.slice(schnitt).includes('sch:fenster:') || 'die Zeitraum-Wahl fehlt';
  });
  // 01.12.2026 (v0.140): der Hinweis „Ab dem zweiten Tag …" ist raus (Karl: kleine Texte weg).
  t('Bei einem einzigen Tag wird keine Kurve gebaut', () => {
    schSetzen([{date:schTage(1), n:9000}]);
    const v = view; view = 'koerper'; renderKoerper(); const h = app.innerHTML; view = v;
    return !h.includes('Schritte-Verlauf') || 'die Kurve wird schon bei einem Tag gebaut';
  });
  /* ⚠️ Ohne einen einzigen Eintrag steht BEWUSST nichts da: die Karte darueber sagt
     schon „noch nichts" und bietet das Feld an. Zwei leere Kaesten untereinander waeren
     dieselbe Auskunft zweimal. */
  t('Ohne Eintrag steht kein zweiter leerer Kasten da', () => {
    schSetzen([]);
    const v = view; view = 'koerper'; renderKoerper(); const h = app.innerHTML; view = v;
    return (!h.includes('Schritte-Verlauf') && !h.includes('Ab dem zweiten Tag'))
      || 'da steht doch etwas';
  });


  /* ⚠️ `lineChart` beschriftet die MITTE der Achse mit (min+max)/2. Bei ungerader Spanne
     ist das eine halbe Zahl -- „8.432,5 Schritte" gibt es nicht. */
  t('Schrittzahlen stehen ohne Nachkomma da', () => {
    return (fmtSchritt(8432.5) === '8.433' && fmtSchritt(8432) === '8.432')
      || (fmtSchritt(8432.5) + ' / ' + fmtSchritt(8432));
  });

  // ---- Der automatische Weg ist wirklich weg, nicht nur unsichtbar ----
  t('Der Kurzbefehl-Weg ist aus dem Quelltext raus', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const reste = ['?schritte=', 'schrittLinkBasis', 'leseSchritteAusLink', 'schritt:kopieren',
                   'ERHALT_SITZEND = ', 'function kcalAusSchritten']
      .filter(w => q.includes(w));
    return reste.length === 0 || 'noch da: ' + reste.join(', ');
  });
  profile.kcal = JSON.parse(SCH_SICHER);

  // ================================================ Ladebildschirm (22.08.2026)
  // Karls Ansage: "Ich brauche einen lade screen mit brock drauf."
  //
  // ⚠️ Die wichtigste Pruefung ist die erste. Der Schirm liegt UEBER der ganzen App -
  // bleibt er stehen, ist die App gesperrt, nicht nur haesslich. Genau das ist in
  // angel-log schon einmal passiert.
  // ⚠️ Seit dem 23.08.2026 geht der Schirm nicht mehr sofort, sondern erst nach
  // SPLASH_MINDESTENS (Karls „der ladescreen ist zu kurz"). Fuer die Pruefung wird die
  // Uhr deshalb vorgestellt - geprueft wird "geht weg, wenn die Zeit um ist".
  t('Der Ladebildschirm geht, wenn die Mindestzeit um ist', () => {
    splashSeit = Date.now() - SPLASH_MINDESTENS - 100;
    splashWeg();
    const el = document.getElementById('splash');
    return (el && el.classList.contains('weg')) || (el ? 'liegt noch drueber' : 'gar nicht da');
  });
  // Die Gegenprobe: laeuft die Mindestzeit noch, MUSS er stehen bleiben. Ohne diese
  // Pruefung wuerde ein spaeteres "sofort weg" niemandem auffallen.
  t('Der Ladebildschirm bleibt stehen, solange die Mindestzeit laeuft', () => {
    const el = document.getElementById('splash');
    el.classList.remove('weg');
    splashSeit = Date.now();          // gerade erst geoeffnet
    splashWeg();
    const steht = !el.classList.contains('weg');
    el.classList.add('weg');          // fuer die folgenden Pruefungen zurueckstellen
    return steht || 'ist sofort verschwunden';
  });
  t('Der Ladebildschirm bleibt im Dokument', () => {
    // Nicht entfernt, nur ausgeblendet - sonst gaebe es beim naechsten render nichts
    // mehr zum Wegnehmen, und die harte Grenze im Kopf liefe ins Leere.
    return !!document.getElementById('splash') || 'wurde entfernt';
  });
  t('Brock steht auf dem Ladebildschirm', () => {
    const img = document.querySelector('#splash img');
    return (img && /brock/.test(img.getAttribute('src'))) || 'kein Brock';
  });
  t('Der Schirm liegt ueber allem', () => {
    const z = +getComputedStyle(document.getElementById('splash')).zIndex;
    return z >= 9000 || ('z-index ' + z);
  });
  // ⚠️ Der Notausstieg muss im KOPF stehen, nicht in der Startroutine: er soll auch dann
  // greifen, wenn das Skript weiter unten gar nicht erst durchlaeuft.
  t('Die harte Zeitgrenze existiert', () => {
    return (typeof SPLASH_HOECHSTENS === 'number' && SPLASH_HOECHSTENS > 0
            && SPLASH_HOECHSTENS <= 10000) || 'keine oder unbrauchbare Grenze';
  });
  t('splashWeg laesst sich zweimal aufrufen', () => {
    splashSeit = Date.now() - SPLASH_MINDESTENS - 100;   // Mindestzeit schon um
    splashWeg(); splashWeg();
    return document.getElementById('splash').classList.contains('weg') || 'Zustand kippt';
  });
  // ⚠️ Das Abbild ist das, was den Farbblitz beim naechsten Start verhindert. Ohne die
  // vier Farben faellt der Schirm auf die Vorgaben aus :root zurueck - bei einer hellen
  // Palette also auf Dunkelgrau, genau das Aufblitzen, das er verhindern soll.
  t('applyTheme legt das Abbild fuer den naechsten Start ab', () => {
    applyTheme();
    const f = DB.get('splash', null);
    if(!f) return 'kein Abbild';
    const fehlt = ['bg','txt','muted','line','img'].filter(k => !f[k]);
    return fehlt.length ? ('fehlt: ' + fehlt.join(', ')) : true;
  });
  t('Das Abbild zeigt den getragenen Rang', () => {
    const xpVorher = profile.xp;
    profile.xp = xpForLevel(50);          // Gigachad
    applyTheme();
    const hoch = DB.get('splash', {}).img;
    profile.xp = 0;
    applyTheme();
    const tief = DB.get('splash', {}).img;
    profile.xp = xpVorher; applyTheme();
    return (hoch !== tief && /brock-9/.test(hoch)) || (hoch + ' / ' + tief);
  });
  // ⚠️ Ein kaputter Eintrag darf den Start nicht kosten - das Kopf-Skript liest ihn, bevor
  // irgendetwas anderes laeuft, und hat keinen Fehlerfang ausser seinem eigenen try.
  t('Ein kaputtes Abbild wirft den Start nicht um', () => {
    localStorage.setItem('gymlog:splash', '{kaputt');
    const r = DB.get('splash', 'ersatz');
    applyTheme();
    return eq(r, 'ersatz');
  });

  /* ================================================ Hinweis auf eine neue Fassung (31.08.2026)
     Karl hatte am 27.08. zweimal die alte Fassung vor sich und hat es einmal als Fehler
     gemeldet ("es sind nur 2 Tutorials da"). Der Service Worker holt das Neue sofort --
     aber ein Fenster, das schon offen steht, behaelt sein HTML.
     ⚠️ **Der Melde-Weg selbst ist hier nicht pruefbar.** `updatefound` und `statechange`
     haengen an `navigator.serviceWorker`, und den gibt es unter `file://` gar nicht.
     Geprueft wird die ausgelagerte Entscheidung -- und der Einbau ueber APP_QUELLE. */
  t('Wartet eine Fassung und laeuft kein Training, ist die Leiste faellig', () => {
    return fassungsLeisteFaellig(true, 'home') === true || 'sie bliebe verborgen';
  });
  /* 🔴 Die Gegenprobe, um die es hier eigentlich geht: mitten im Training darf nichts
     aufpoppen, was beim Antippen die Seite neu laedt. */
  t('Mitten im Training wird sie zurueckgehalten', () => {
    return fassungsLeisteFaellig(true, 'workout') === false || 'sie erscheint im Training';
  });
  t('Ohne wartende Fassung erscheint sie nie', () => {
    return (fassungsLeisteFaellig(false, 'home') === false
         && fassungsLeisteFaellig(undefined, 'home') === false) || 'sie erscheint grundlos';
  });
  t('Beim Start ist die Leiste da, aber unsichtbar', () => {
    const el = document.getElementById('neufassung');
    if(!el) return 'die Leiste fehlt im Dokument';
    return el.classList.contains('show') === false || 'sie steht schon beim Start offen';
  });
  /* 🔴 Der Einbau statt nur des Teils: eine Entscheidung, die niemand abruft, ist keine. */
  t('render() holt einen zurueckgehaltenen Hinweis nach', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return rumpf(q, 'render').indexOf('neueFassungPruefen()') > -1
      || 'render() fragt nicht nach';
  });
  /* ⚠️ Ohne `controller` in der Bedingung saehe JEDER neue Nutzer beim allerersten Start
     "Neue Fassung ist da" -- `installed` ist auch der Zustand der Erstinstallation. */
  t('Die Erstinstallation loest keinen Hinweis aus', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf("neu.state === 'installed'");
    if(i < 0) return 'die Bedingung steht nicht da';
    return q.slice(i, i + 160).indexOf('navigator.serviceWorker.controller') > -1
      || 'installed wird ohne controller-Abfrage geglaubt';
  });
  /* Reihenfolge, wie beim Abmelden: erst wegschreiben, dann neu laden. Andersherum kostet
     ein Klick auf die Leiste den zuletzt eingetippten Satz. */
  t('Der Klick schreibt weg, BEVOR er neu laedt', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const i = q.indexOf("leiste.addEventListener('click'");
    if(i < 0) return 'der Klick-Anschluss fehlt';
    const r = q.slice(i, i + 400).replace(/\/\*[\s\S]*?\*\//g, '');
    const f = r.indexOf('flushSync()'), l = r.indexOf('location.reload()');
    if(f < 0 || l < 0) return 'einer der beiden Schritte fehlt';
    return f < l || 'es wird neu geladen, bevor gespeichert ist';
  });
  /* 🔴 Und die Pruefung, die den eigentlichen Fund vom 31.08.2026 festhaelt: `APP_FASSUNG`
     stand 22 Fassungen lang auf 'v32', waehrend sw.js schon bei 'gymlog-v54' war. Der
     Kommentar "mit der Cacheversion in sw.js gleichziehen" stand die ganze Zeit daneben --
     **ein Kommentar haelt nichts fest.** Jede Problemmeldung trug die falsche Nummer.
     ⚠️ Und es haengt mehr daran als die Meldung: wird sw.js NICHT hochgezaehlt, laedt der
     Browser den Service Worker gar nicht erst neu -- dann bleibt der Hinweis oben fuer
     immer stumm, ohne dass irgendwo etwas rot wird. */
  t('APP_FASSUNG und die Cacheversion in sw.js ziehen gleich', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const s = window.SW_QUELLE || ''; if(!s) return 'SW_QUELLE fehlt';
    /* ⚠️ Ab v0.063 (02.09.2026, Beta-Schema): "v" + Zahl mit Punkt statt nur Ziffern.
       Der Regex MUSS den Punkt mitnehmen -- sonst laese er bei 'v0.063' nur 'v0' und
       beide Seiten waeren trotzdem "gleich", selbst wenn sw.js laengst weiter waere. */
    const a = q.match(/APP_FASSUNG\s*=\s*'(v[\d.]+)'/);
    const b = s.match(/CACHE\s*=\s*'gymlog-(v[\d.]+)'/);
    if(!a) return 'APP_FASSUNG nicht gefunden';
    if(!b) return 'die Cacheversion in sw.js nicht gefunden';
    return a[1] === b[1] || ('App steht auf ' + a[1] + ', sw.js auf ' + b[1]);
  });



  /* ================================================ Karls Ansage vom 31.08.2026: der Satz raus
     "Die Gewichtskurve steht, aber es fehlen Essenstage: 0 von mindestens 4 ..."
     Dieselbe Behandlung wie der Wiegungs-Satz am 27.08.: keine Karte statt einer leeren. */
  t('Der Satz ueber fehlende Essenstage steht nicht mehr im Quelltext', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    return q.indexOf('es fehlen Essenstage') === -1 || 'der Satz steht noch da';
  });

  /* ================================ Die Bestenliste und das Netz (Fund 4, 01.09.2026)
     Der Vertrag steht seit jeher im Quelltext: null = noch nicht geladen, [] = leer,
     false = gibt es serverseitig nicht. Gebrochen hat ihn die ERSTE ZEILE --
     `ensureToken()` gibt auch bei Netzfehler und 5xx false zurueck.
     Auf dem Bildschirm stand dann "Die Bestenliste ist noch nicht eingerichtet" samt
     Verweis auf supabase-bestenliste.sql: keine ausbleibende Antwort, sondern eine
     falsche Arbeitsanweisung.
     🔴 Die alten Pruefungen reichten false, null und [] direkt ans Zeichnen --
     sie pruefen, dass jeder Zustand richtig ANGEZEIGT wird, nie welchen Zustand
     bestenlisteHolen tatsaechlich LIEFERT. Das Teil war geprueft, der Einbau nicht. */
  const mitServer = async (antwort, fn) => {
    const mF = window.fetch, mE = window.ensureToken, mS = session;
    session = { access_token:'test', user:{id:'u1'} };
    window.ensureToken = async () => true;
    window.fetch = typeof antwort === 'function' ? antwort : (async () => antwort);
    try { return await fn(); }
    finally { window.fetch = mF; window.ensureToken = mE; session = mS; }
  };

  await tA('Kein Netz heisst "gerade nicht", nicht "gibt es nicht"', async () =>
    mitServer(async () => { throw new Error('kein Netz'); },
      async () => eq(await bestenlisteHolen(), null)));
  await tA('Ein ueberlasteter Server heisst nicht "nicht eingerichtet"', async () =>
    mitServer({ ok:false, status:503, json: async () => ({}) },
      async () => eq(await bestenlisteHolen(), null)));
  /* ⚠️ Und die Gegenrichtung: 404 heisst wirklich "die Tabelle fehlt". Ohne diese
     Pruefung koennte man Fund 4 "reparieren", indem man nie mehr false liefert -- dann
     saehe niemand mehr, dass das SQL fehlt. */
  await tA('Fehlt die Tabelle wirklich, sagt es das auch', async () =>
    mitServer({ ok:false, status:404, json: async () => ({}) },
      async () => eq(await bestenlisteHolen(), false)));
  await tA('Eine abgelaufene Anmeldung leert die Liste nicht', async () => {
    const mE = window.ensureToken, mS = session;
    session = { access_token:'test', user:{id:'u1'} };
    window.ensureToken = async () => false;
    try { return eq(await bestenlisteHolen(), null); }
    finally { window.ensureToken = mE; session = mS; }
  });
  await tA('Antwortet der Server, kommt die Liste durch', async () =>
    mitServer({ ok:true, status:200, json: async () => [{user_id:'a', name:'Karl', xp:5}] },
      async () => { const r = await bestenlisteHolen();
        return (Array.isArray(r) && r.length === 1) || JSON.stringify(r); }));

  /* ================================ Die Melde-Schlange (Fund 5, 01.09.2026)
     🔴 Eine dauerhaft abgewiesene Meldung blieb vorn stehen und alles dahinter kam
     nie mehr los. Genau die Sackgasse, vor der der Kommentar beim Stapelversand warnt --
     der Umbau auf Einzelversand hat die Nachbarn befreit, den Kopf nicht.
     Fuer Karl sah es so aus: "Danke! Meldung ist raus.", ein Fehler-Toast fuer 1,8
     Sekunden, und danach kam nie wieder etwas in Discord an. */
  const mitSchlange = async (eintraege, antwort, fn) => {
    const mF = window.fetch, mE = window.ensureToken, mS = session;
    const mL = localStorage.getItem(MELD_KEY);
    session = { access_token:'test', user:{id:'u1'} };
    window.ensureToken = async () => true;
    meldungenSchreiben(eintraege);
    DB.set(MELD_ABGELEHNT, []);
    window.fetch = antwort;
    try { return await fn(); }
    finally { window.fetch = mF; window.ensureToken = mE; session = mS;
              DB.set(MELD_ABGELEHNT, []);
              if(mL === null) localStorage.removeItem(MELD_KEY);
              else localStorage.setItem(MELD_KEY, mL); }
  };
  const meld = (id) => ({ id, text:'x'+id, umfeld:{}, erstellt:new Date().toISOString() });

  await tA('Eine abgewiesene Meldung blockiert die naechsten nicht', async () =>
    mitSchlange([meld('a'), meld('b'), meld('c')],
      async (u, o) => { const koerper = JSON.parse(o.body);
        return koerper.id === 'a' ? { ok:false, status:400, text: async () => 'kaputt' }
                                  : { ok:true, status:201, text: async () => '' }; },
      async () => {
        try { await meldungenNachreichen(); } catch(e) {}
        const rest = meldungenLesen();
        return rest.length === 0 || ('es liegen noch ' + rest.length + ' in der Schlange: '
          + rest.map(x=>x.id).join(','));
      }));
  await tA('Die abgewiesene Meldung geht nicht verloren', async () =>
    mitSchlange([meld('a'), meld('b')],
      async (u, o) => JSON.parse(o.body).id === 'a'
        ? { ok:false, status:400, text: async () => 'kaputt' }
        : { ok:true, status:201, text: async () => '' },
      async () => {
        try { await meldungenNachreichen(); } catch(e) {}
        const w = abgelehnteLesen();
        return (w.length === 1 && w[0].id === 'a' && w[0].status === 400) || JSON.stringify(w);
      }));
  await tA('Der Fehler wird gesagt, nicht verschluckt', async () =>
    mitSchlange([meld('a')],
      async () => ({ ok:false, status:400, text: async () => 'kaputt' }),
      async () => {
        try { await meldungenNachreichen(); return 'es kam kein Fehler heraus'; }
        catch(e) { return /abgewiesen/.test(String(e.message||e))
          || ('unerwarteter Text: ' + e.message); }
      }));
  /* ⚠️ Ein 5xx ist etwas anderes: der Server ist nur gerade ueberlastet. Da MUSS
     alles liegenbleiben -- sonst wuerfe eine Wartung die ganze Schlange weg. */
  await tA('Eine Serverwartung wirft die Schlange nicht weg', async () =>
    mitSchlange([meld('a'), meld('b')],
      async () => ({ ok:false, status:503, text: async () => 'wartung' }),
      async () => {
        try { await meldungenNachreichen(); } catch(e) {}
        return eq(meldungenLesen().length, 2);
      }));
  await tA('Die Bremse laesst die Meldung liegen', async () =>
    mitSchlange([meld('a')],
      async () => ({ ok:false, status:400, text: async () => 'GYM_BREMSE:7' }),
      async () => {
        try { await meldungenNachreichen(); } catch(e) { return 'die Bremse kam als Fehler'; }
        return (meldungenLesen().length === 1 && abgelehnteLesen().length === 0)
          || 'die gebremste Meldung wurde beiseitegelegt';
      }));
  /* 🔴 Die zweite Haelfte von Fund 5, und sie ist eine Handregel: das Wort muss
     woertlich mit supabase-meldungen.sql uebereinstimmen. Wird es dort umformuliert,
     gilt die Drosselung hier als harter Fehler -- und die Schlange steht.
     Gebaut wie die APP_FASSUNG-Pruefung: Quelltext gegen Quelltext. */
  t('GYM_BREMSE steht wortgleich in der Datenbank', () => {
    const sql = (window.SQL_QUELLEN || {})['supabase-meldungen.sql'];
    if(!sql) return 'supabase-meldungen.sql nicht hereingereicht';
    return sql.indexOf(GYM_BREMSE) !== -1
      || ('die App sucht nach "' + GYM_BREMSE + '", im SQL steht das nicht');
  });

  /* ⚠️ Bewusst KEIN Abbruch: die Funktion koennte in der Datenbank schlicht
     fehlen, und dann kaeme niemand mehr ins Konto. Geprueft wird deshalb, dass die
     Registrierung weiterlaeuft -- und dass sie es nicht STILL tut. */
  await tA('Ein nicht erreichbarer Namens-Test stoppt die Anmeldung nicht', async () => {
    let gesagt = '';
    const mF = window.fetch, mT = window.toast;
    window.toast = (m) => { gesagt = m; };
    let rufe = 0;
    window.fetch = async () => { rufe++;
      if(rufe === 1) return { ok:false, status:404, json: async () => ({}) };   // der Namens-Test
      return { ok:false, status:400, json: async () => ({msg:'signup aus'}) };  // die Registrierung selbst
    };
    let fehler = '';
    try { await authSignUp('karl', 'k@x.de', 'geheim'); }
    catch(e) { fehler = String(e); }
    finally { window.fetch = mF; window.toast = mT; }
    if(/vergeben/.test(fehler)) return 'die Registrierung wurde als "Name vergeben" abgewiesen';
    return /geprüft/.test(gesagt) || ('es wurde nichts gesagt (toast: "' + gesagt + '")');
  });

  /* ================================ Aufgerufen, aber nirgends angelegt (Funde 6 und 9)
     🔴 Zwei Datenbank-Funktionen standen in KEINER .sql dieses Ordners:
     `username_taken` und `delete_own_account`. Wer das Supabase-Projekt aus diesen
     Dateien neu aufsetzt, bekommt eine Installation, in der Konten grundsaetzlich nur
     halb geloescht werden -- und nichts im Repo verraet, dass eine Datei fehlt.
     Ein RPC-Name ist eine Zeichenkette, die sonst niemand prueft. */
  t('Jede aufgerufene Datenbank-Funktion ist auch angelegt', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const sql = Object.values(window.SQL_QUELLEN || {}).join('\n');
    if(!sql) return 'keine .sql hereingereicht';
    const namen = new Set();
    let m;
    const re1 = /rest\/v1\/rpc\/([a-z_][a-z0-9_]*)/g;
    while((m = re1.exec(q))) namen.add(m[1]);
    const re2 = /supaRPC\(\s*'([a-z_][a-z0-9_]*)'/g;
    while((m = re2.exec(q))) namen.add(m[1]);
    const fehlt = Array.from(namen).filter(n =>
      !(new RegExp('create\\s+(or\\s+replace\\s+)?function\\s+(public\\.)?' + n + '\\b')).test(sql));
    return fehlt.length === 0
      || ('wird gerufen, aber nirgends angelegt: ' + fehlt.join(', '));
  });

  /* ================================ Was ohne Netz da ist (Fund 7, 01.09.2026)
     🔴 zxing.min.js (336 KB, der iPhone-Weg zum Scannen) stand nicht in der
     Vorlade-Liste. Auf Karls Geraet faellt das nie auf -- Chrome/Android nimmt
     BarcodeDetector. Es trifft genau eine Person: frische Installation, iPhone, erster
     Scan im Keller-Gym. Der meldet "das Scannen geht nicht", und hier ist nichts
     nachzustellen.
     ⚠️ sw.js LAEUFT in den Pruefungen nie -- gelesen wird sein Quelltext. */
  /* ⚠️ Diese Pruefung war beim ersten Anlauf GRUEN, obwohl zxing.min.js aus der
     Liste heraus war: sie suchte im ganzen sw.js -- und der Dateiname stand auch im
     Kommentar darueber. Jetzt wird nur die Liste selbst durchsucht.
     🔴 Dritter Fall dieser Bauform an einem Tag, diesmal an mir selbst. */
  const assetsListe = () => {
    const s = window.SW_QUELLE || '';
    return (s.match(/const ASSETS = \[[\s\S]*?\];/) || [''])[0];
  };
  /* 🔴 Und die Pruefung, die den Fund ueberdauert: nicht der eine Dateiname,
     sondern die FORM. Alles, was index.html unter './...' nachlaedt, muss in der
     Vorlade-Liste stehen -- sonst wandert derselbe Fehler beim naechsten Bild weiter. */
  t('Alles Nachgeladene steht in der Vorlade-Liste', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const liste = assetsListe(); if(!liste) return 'ASSETS-Liste nicht gefunden';
    const dateien = new Set();
    /* ⚠️ Der Punkt MITTEN im Namen ist der Grund, warum das hier beim ersten Anlauf
       nichts fand: `zxing.min.js` heisst nicht `zxing` + Endung. Ein Zeichenvorrat ohne
       Punkt hat ausgerechnet die eine Datei uebersehen, um die es ging. */
    let m; const re = /['"`]\.\/([A-Za-z0-9_.\-]+\.(?:js|png|svg|webmanifest))['"`]/g;
    while((m = re.exec(q))) dateien.add(m[1]);
    const fehlt = Array.from(dateien).filter(f => liste.indexOf("'./" + f + "'") < 0);
    return fehlt.length === 0
      || ('wird nachgeladen, ist aber nicht vorgeladen: ' + fehlt.join(', '));
  });

  /* ================================ Der kaputte Plan-Link (Fund 8, 01.09.2026)
     🔴 Der Fehlerfang war leer, und die Adresse war vorher schon bereinigt: ein
     abgeschnittener Link machte GAR NICHTS, und Neuladen brachte auch nichts mehr.
     Drei Faelle sahen fuer Karl identisch aus -- Link kaputt, Empfaenger hat eine alte
     Fassung, oder Plan-Teilen geht grundsaetzlich nicht. */
  const mitLink = (hash, fn) => {
    const mH = location.hash, mP = planImport, mF = planImportFehler, mG = importFehlerGezeigt;
    location.hash = hash; planImport = null; planImportFehler = ''; importFehlerGezeigt = false;
    try { return fn(); }
    finally { location.hash = mH; planImport = mP; planImportFehler = mF;
              importFehlerGezeigt = mG; }
  };
  t('Ein zerrissener Link bleibt nicht stumm', () => mitLink('#p=xTOTALKAPUTT', () => {
    leseImportAusLink();
    return planImportFehler !== '' || 'es wurde nichts gemerkt';
  }));
  /* ⚠️ Der zweite Teil des Fundes, und der wiegt schwerer als die Meldung: solange
     der Link in der Adresse steht, ist Neuladen ein echter zweiter Versuch. Vorher war
     er weg, BEVOR ueberhaupt entpackt wurde. */
  t('Ein misslungener Link bleibt in der Adresse stehen', () => mitLink('#p=xTOTALKAPUTT', () => {
    leseImportAusLink();
    return /p=/.test(location.hash) || 'die Adresse wurde trotzdem geraeumt';
  }));
  t('Ein gelungener Link wird aus der Adresse geraeumt', () => {
    const code = planCode(activeProg());
    return mitLink('#p=' + code, () => {
      leseImportAusLink();
      return (!!planImport && !/p=/.test(location.hash))
        || ('planImport=' + !!planImport + ' hash=' + location.hash.slice(0, 20));
    });
  });
  t('Die drei Faelle bekommen drei verschiedene Texte', () => {
    const a = importFehlerText('alt'), b = importFehlerText('leer'), c = importFehlerText('kaputt');
    return (!!a && !!b && !!c && a !== b && b !== c && a !== c) || 'zwei Texte sind gleich';
  });




  /* ================================ Verbindung testen im Admin-Panel (02.09.2026)
     Idee 6, aber nach Karls Ansage NICHT fuer alle Nutzer -- nur im Admin-Panel.
     Direkte Antwort auf den Foto-Fund: ein Knopf, der wirklich abschickt, statt nur zu
     dokumentieren, was der Aufruf angeblich tut. */
  /* ⚠️ MUSS auf ein asynchrones fn() warten, bevor der Zustand zurueckgestellt
     wird -- ein try/finally allein tut das NICHT: finally laeuft, sobald fn() eine
     Promise ZURUECKGIBT, nicht wenn sie sich erfuellt. Genau das ist beim ersten Anlauf
     passiert: adminVerbindung wurde zurueckgesetzt, WAEHREND adminTestVerbindung() noch
     mitten in seiner eigenen Zusicherung stand -- derselbe Fehler in der Form, die heute
     schon zweimal an anderer Stelle aufgetreten ist (Datei zurueckstellen vor statt nach
     dem Berichten). `render()` verlangt ausserdem fuer JEDE Ansicht eine Sitzung. */
  const mitAdmin = (fn) => {
    const dV = devAdmin, vV = adminVerbindung, sV = session;
    devAdmin = true; adminVerbindung = {off:null, supa:null, google:null};
    session = {user:{id:'test'}, expires_at: Date.now() + 3600e3, access_token:'x'};
    const wieder = () => { devAdmin = dV; adminVerbindung = vV; session = sV; };
    const r = fn();
    if(r && typeof r.then === 'function')
      return r.then(v => { wieder(); return v; }, e => { wieder(); throw e; });
    wieder(); return r;
  };
  t('Ohne Admin-Modus ist der Knopf gar nicht da', () => {
    const dV = devAdmin; devAdmin = false;
    view = 'admin'; render();
    const h = app.innerHTML;
    devAdmin = dV; view = 'home'; render();
    return !h.includes('data-testverbindung') || 'die Karte steht auch ohne Admin-Modus da';
  });
  t('Im Admin-Panel steht der Supabase-Test', () => mitAdmin(() => {
    view = 'admin'; render();
    const h = app.innerHTML;
    view = 'home'; render();
    return h.includes('data-testverbindung="supa"') || 'der Knopf fehlt';
  }));
  /* ⚠️ Und der ECHTE Klick, nicht der direkte Aufruf -- die Pruefungen darueber
     rufen adminTestVerbindung() unmittelbar auf und pruefen damit nie, ob der Knopf im
     Admin-Panel ueberhaupt an der Delegation haengt. Gegenprobe gemacht: ohne die Zeile
     `if(t.dataset.testverbindung){...}` blieben alle bisherigen Pruefungen gruen. */
  await tA('Ein Klick auf Testen loest wirklich den Aufruf aus', async () => mitAdmin(async () => {
    view = 'admin'; render();
    const mF = window.fetch;
    window.fetch = async () => ({ ok:true, status:200, json: async () => ([]) });
    const btn = document.querySelector('[data-testverbindung="supa"]');
    if(!btn){ window.fetch = mF; return 'Knopf nicht im DOM'; }
    btn.dispatchEvent(new MouseEvent('click', {bubbles:true}));
    await new Promise(r => setTimeout(r, 0));
    window.fetch = mF;
    view = 'home'; render();
    return (adminVerbindung.supa && adminVerbindung.supa.ok === true) || JSON.stringify(adminVerbindung.supa);
  }));
  await tA('Supabase: eine 200er-Antwort gilt als erreicht', async () => mitAdmin(async () => {
    const mF = window.fetch;
    window.fetch = async () => ({ ok:true, status:200 });
    try { await adminTestVerbindung('supa'); }
    finally { window.fetch = mF; }
    return adminVerbindung.supa.ok === true || JSON.stringify(adminVerbindung.supa);
  }));
  /* 🔴 Karls Meldung vom Handy, 02.09.2026: hier stand "Antwort 401", weil der
     Aufruf nur 'apikey' schickte -- Supabase verlangt zusaetzlich 'Authorization'.
     Die Pruefung darueber haette das NICHT gefangen: sie prueft nur, dass irgendein
     fetch passiert, nicht WELCHE Header dabei sind. Genau die Bauform des Tages --
     eine Pruefung, die grün ist, weil sie das Falsche prueft. */
  await tA('Supabase: der Aufruf schickt Authorization mit, nicht nur apikey', async () => mitAdmin(async () => {
    const mF = window.fetch;
    let header = null;
    window.fetch = async (u, o) => { header = (o && o.headers) || {}; return { ok:true, status:200 }; };
    try { await adminTestVerbindung('supa'); }
    finally { window.fetch = mF; }
    if(!header.apikey) return 'apikey fehlt';
    return !!header.Authorization || 'Authorization fehlt -- genau der 401-Fund vom 02.09.';
  }));
  /* 🔴 Der ZWEITE Supabase-Fund vom 02.09.2026, direkt nachdem der erste
     (Authorization fehlte) live war: Karl meldete erneut 401. Gegen Supabase getestet
     (curl, echter Schluessel) -- die NACKTE Wurzel '/rest/v1/' verlangt einen
     'secret'-Schluessel, unabhaengig von jeder Kopfzeile. Eine echte Tabelle geht mit
     dem 'publishable'-Schluessel der App tadellos.
     ⚠️ Diese Pruefung haelt die FORM fest, nicht nur den Header: das Ziel
     muss eine echte Tabelle sein, nicht die blanke API-Wurzel -- sonst waere der Fund
     beim naechsten Umbau wieder nur eine Kopfzeile entfernt, aber am selben Ziel. */
  await tA('Supabase-Test zielt auf eine echte Tabelle, nicht auf die blanke API-Wurzel', async () => mitAdmin(async () => {
    const mF = window.fetch;
    let ziel = null;
    window.fetch = async (u) => { ziel = String(u); return { ok:true, status:200 }; };
    try { await adminTestVerbindung('supa'); }
    finally { window.fetch = mF; }
    if(!ziel) return 'kein Aufruf registriert';
    if(/\/rest\/v1\/?['"?]?$/.test(ziel.replace(SUPA_URL,''))) return 'zielt auf die blanke Wurzel: ' + ziel;
    return /\/rest\/v1\/[a-z_]+/.test(ziel) || ('kein Tabellenname im Ziel erkennbar: ' + ziel);
  }));

  /* ================================ Ein globaler Fehlerfang (02.09.2026, Idee 1)
     Bis heute gab es kein window.onerror und kein unhandledrejection. Jeder Fehler aus
     einem Klick-Handler verschwand in einer Handy-Konsole, die niemand aufmacht. */
  const mitFehlerfang = (fn) => {
    const gV = fehlerGesehen, lV = letzterFehler;
    fehlerGesehen = new Set(); letzterFehler = null;
    document.getElementById('fehlerbanner').classList.remove('show');
    try { return fn(); }
    finally { fehlerGesehen = gV; letzterFehler = lV;
              document.getElementById('fehlerbanner').classList.remove('show'); }
  };

  t('Ein echter Fehler zeigt die Leiste', () => mitFehlerfang(() => {
    fehlerFangen('Testfehler XYZ', 'irgendwo.js:12');
    const l = document.getElementById('fehlerbanner');
    return (l.classList.contains('show') && letzterFehler && /XYZ/.test(letzterFehler.text))
      || 'Leiste steht nicht oder Text fehlt';
  }));
  /* ⚠️ Genau die zwei Filter aus der Idee: bekanntes Rauschen zeigt NICHTS. Ohne diese
     Pruefung koennte ein kuenftiger Umbau versehentlich jede Kleinigkeit anzeigen und
     die Leiste zur Tapete machen, die niemand mehr liest. */
  t('ResizeObserver-Rauschen zeigt nichts', () => mitFehlerfang(() => {
    fehlerFangen('ResizeObserver loop completed with undelivered notifications.', '');
    return !document.getElementById('fehlerbanner').classList.contains('show') || 'trotzdem angezeigt';
  }));
  t('Ein "Script error." ohne Zeile zeigt nichts', () => mitFehlerfang(() => {
    fehlerFangen('Script error.', '');
    return !document.getElementById('fehlerbanner').classList.contains('show') || 'trotzdem angezeigt';
  }));
  /* 🔴 Und die Gegenrichtung dazu: ein "Script error." MIT Zeile ist ein echter Fehler
     aus dem eigenen Code (manche Browser kuerzen die Meldung, behalten aber die Zeile) --
     der darf nicht denselben Filter treffen wie das fremde Skript ohne jede Angabe. */
  t('Ein "Script error." MIT Zeile wird trotzdem gezeigt', () => mitFehlerfang(() => {
    fehlerFangen('Script error.', 'index.html:42');
    return document.getElementById('fehlerbanner').classList.contains('show') || 'wurde gefiltert';
  }));
  t('Dieselbe Meldung erscheint nur einmal je Sitzung', () => mitFehlerfang(() => {
    fehlerFangen('Wiederholter Fehler', 'a.js:1');
    document.getElementById('fehlerbanner').classList.remove('show');   // von Hand weggenommen
    fehlerFangen('Wiederholter Fehler', 'a.js:1');                      // derselbe Fehler nochmal
    return !document.getElementById('fehlerbanner').classList.contains('show')
      || 'ist ein zweites Mal erschienen';
  }));
  t('Eine andere Meldung erscheint trotzdem', () => mitFehlerfang(() => {
    fehlerFangen('Erster Fehler', 'a.js:1');
    fehlerFangen('Zweiter, anderer Fehler', 'b.js:2');
    return (letzterFehler && /Zweiter/.test(letzterFehler.text)) || 'die zweite Meldung kam nicht durch';
  }));
  t('"Schicken" legt eine Meldung in die Schlange', () => mitFehlerfang(() => {
    const mL = localStorage.getItem(MELD_KEY); meldungenSchreiben([]);
    fehlerFangen('Meldbarer Fehler', 'x.js:9');
    const el = document.createElement('button'); el.dataset.act = 'fehlerbanner:melden';
    document.body.appendChild(el);
    el.dispatchEvent(new MouseEvent('click', {bubbles:true}));
    el.remove();
    const l = meldungenLesen();
    const ok = l.length === 1 && /Meldbarer Fehler/.test(l[0].text);
    if(mL === null) localStorage.removeItem(MELD_KEY); else localStorage.setItem(MELD_KEY, mL);
    return ok || ('Schlange: ' + JSON.stringify(l));
  }));
  t('"Verwerfen" legt nichts in die Schlange und raeumt die Leiste weg', () => mitFehlerfang(() => {
    const mL = localStorage.getItem(MELD_KEY); meldungenSchreiben([]);
    fehlerFangen('Nicht gemeldeter Fehler', 'y.js:3');
    const el = document.createElement('button'); el.dataset.act = 'fehlerbanner:weg';
    document.body.appendChild(el);
    el.dispatchEvent(new MouseEvent('click', {bubbles:true}));
    el.remove();
    const l = meldungenLesen(), zeigt = document.getElementById('fehlerbanner').classList.contains('show');
    if(mL === null) localStorage.removeItem(MELD_KEY); else localStorage.setItem(MELD_KEY, mL);
    return (l.length === 0 && !zeigt) || ('Schlange: ' + l.length + ' Leiste sichtbar: ' + zeigt);
  }));
  /* 🔴 Und der Einbau, nicht nur der Baustein: haengen die beiden Erkenner wirklich am
     Fenster, oder gibt es sie nur als Funktion, die niemand aufruft? Textprobe wie bei
     APP_FASSUNG. */
  t('Beide Erkenner haengen wirklich am Fenster', () => {
    const q = window.APP_QUELLE || ''; if(!q) return 'APP_QUELLE fehlt';
    const hatError = /addEventListener\(\s*['"]error['"]/.test(q);
    const hatRejection = /addEventListener\(\s*['"]unhandledrejection['"]/.test(q);
    return (hatError && hatRejection) || ('error=' + hatError + ' unhandledrejection=' + hatRejection);
  });

  /* ================================ Anfaenger-Frage im Assistenten (02.09.2026)
     Karls Ansage: "sollte immer ein ganzkoerper training und nur 3 trainingstage drinne
     haben" fuer die ersten Monate -- "natuerlich aenderbar", mit einer neuen Frage direkt
     beim Start ("wenn man plan einrichten drueckt"). Drei Stufen: Anfaenger (seine
     Vorgabe, < 1 Jahr) + Fortgeschritten/Erfahren (meine Ergaenzung). */
  const mitOnboard = (fn) => {
    const sV=session, pV=profile, prV=programs, vV=view, dV=obDraft, stV=obStep;
    session = {user:{id:'test'}, expires_at:Date.now()+3600e3, access_token:'x'};
    profile = {xp:0, weights:[], onboarded:true};
    programs = [];
    startOnboard();
    obDraft.name = 'Test';   // seit 22.09.2026 Pflicht, sonst baut ob:finish nichts
    try { return fn(); }
    finally { session=sV; profile=pV; programs=prV; view=vV; obDraft=dV; obStep=stV; }
  };
  const klick = (act) => { const el=document.createElement('button'); el.dataset.act=act;
    document.body.appendChild(el); el.dispatchEvent(new MouseEvent('click',{bubbles:true})); el.remove(); };

  t('Der Assistent beginnt mit der Erfahrungsfrage', () => mitOnboard(() => {
    const h = app.innerHTML;
    return /Wie lange trainierst du schon/.test(h) || 'falscher Schritt: ' + h.slice(0,120);
  }));
  t('Ohne Wahl geht der Weiter-Knopf nicht auf', () => mitOnboard(() => {
    return /data-act="ob:next"[^>]*disabled/.test(app.innerHTML) || 'Weiter ist nicht gesperrt';
  }));
  t('"Anfaenger" stellt auf 3 mal pro Woche, ohne Tage vorauszuwaehlen', () => mitOnboard(() => {
    obDraft.n = 5; obDraft.days = [0,1,2,3,4];   // vorher etwas anderes eingestellt
    klick('ob:erf:anfaenger');
    return (obDraft.n === 3 && obDraft.days.length === 0)
      || ('n=' + obDraft.n + ' days=' + JSON.stringify(obDraft.days));
  }));
  /* ⚠️ "aenderbar", Karls eigenes Wort -- die Vorauswahl darf kein Kaefig sein. */
  t('Nach "Anfaenger" laesst sich trotzdem auf 5 Tage umstellen', () => mitOnboard(() => {
    klick('ob:erf:anfaenger');
    klick('ob:n:5');
    return eq(obDraft.n, 5);
  }));
  t('"Fortgeschritten" aendert die Tage nicht', () => mitOnboard(() => {
    obDraft.n = 4; obDraft.days = [0,1,3,4];
    klick('ob:erf:fortgeschritten');
    return (obDraft.n === 4 && JSON.stringify(obDraft.days) === JSON.stringify([0,1,3,4]))
      || ('n=' + obDraft.n + ' days=' + JSON.stringify(obDraft.days));
  }));
  await tA('Anfaenger + 3 Tage baut wirklich Ganzkoerper A/B/A, nicht Push/Pull/Legs', async () => mitOnboard(() => {
    klick('ob:erf:anfaenger'); obDraft.days = [0,2,4];
    klick('ob:finish');                            // ob:finish prueft obStep nicht, direkt moeglich
    const namen = programs[0].plans.map(p=>p.name);
    return (namen.length === 3 && namen[0] === 'Ganzkörper A' && namen[1] === 'Ganzkörper B'
            && namen[2] === 'Ganzkörper A') || JSON.stringify(namen);
  }));
  /* 🔴 Die Regel gilt bewusst NUR bei drei Tagen -- "nur 3 trainingstage" war Teil der
     Ansage. Wer als Anfaenger trotzdem 5 Tage waehlt, bekommt den normalen 5er-Split,
     keinen erfundenen Ganzkoerper-Fuenftage-Plan. */
  await tA('Anfaenger mit 5 Tagen bekommt KEINEN Ganzkoerper-Sonderfall', async () => mitOnboard(() => {
    klick('ob:erf:anfaenger'); klick('ob:n:5'); obDraft.days = [0,1,2,3,4];
    klick('ob:finish');
    const namen = programs[0].plans.map(p=>p.name);
    return namen.indexOf('Ganzkörper A') === -1 || 'Ganzkörper A steht trotzdem im 5er-Plan: ' + JSON.stringify(namen);
  }));
  await tA('1 mal pro Woche ist Ganzkoerper, 7 mal baut sieben Trainings', async () => mitOnboard(() => {
    const bau = (n, tage) => { programs = []; startOnboard(); obDraft.name = 'T'; obDraft.erfahrung = 'erfahren';
      klick('ob:n:' + n); obDraft.days = tage; klick('ob:finish'); return programs[0].plans; };
    const eins = bau(1, [2]), sieben = bau(7, [0,1,2,3,4,5,6]);
    if(eins.length !== 1 || eins[0].name !== 'Ganzkörper') return '1x: ' + eins.map(p=>p.name).join(',');
    return (sieben.length === 7 && sieben.every(p => p.exercises.length)) || '7x: ' + sieben.length;
  }));
  /* ⚠️ Gegen den Fund, der heute schon zweimal aufgetreten ist: dieselbe Lehre an zwei
     Aufrufstellen. Die Zusammenfassung MUSS denselben Split zeigen wie das, was
     ob:finish tatsaechlich baut -- beide rufen splitFuer() auf, nicht zwei eigene
     Rechnungen. */
  t('Die Zusammenfassung zeigt denselben Split wie das fertige Training', () => mitOnboard(() => {
    klick('ob:erf:anfaenger'); obDraft.days = [0,2,4];
    for(let i=0;i<5;i++) klick('ob:next');   // Tage -> Wochentage -> Volumen -> Favoriten -> Zusammenfassung
    const h = app.innerHTML;
    return (/Ganzkörper A/.test(h) && /Ganzkörper B/.test(h)) || 'Zusammenfassung zeigt nicht Ganzkörper: ' + h.slice(0,300);
  }));
  t('profile.erfahrung bleibt nach dem Abschluss stehen', () => mitOnboard(() => {
    klick('ob:erf:erfahren');
    klick('ob:finish');
    return eq(profile.erfahrung, 'erfahren');
  }));

  const obText = () => app.innerText || app.textContent;
  t('Die gestrichenen Saetze stehen in keinem Schritt mehr', () => mitOnboard(() => {
    klick('ob:erf:anfaenger'); obDraft.favs = ['Bankdrücken'];
    const weg = ['Danach richtet sich, wie', 'Ganzkörper A/B im Wechsel', 'Ausgewählt = Training',
      'Optional — was du hier', 'Kommt als', 'Übungen pro Einheit', 'Sätze ×'];
    for(let st = OB_ERST; st <= OB_LAST; st++){
      obStep = st; renderOnboard();
      const txt = obText();
      const da = weg.filter(w => txt.includes(w));
      if(da.length) return 'Schritt ' + st + ': ' + da.join(' | ');
    }
    return true;
  }));
  t('„empfohlen" steht bei Anfaengern nur bei 3 mal pro Woche', () => mitOnboard(() => {
    klick('ob:erf:anfaenger'); klick('ob:next');
    const da = () => { const e = app.querySelector('.ob-empf'); return !!e && getComputedStyle(e).visibility === 'visible'; };
    if(!da()) return 'fehlt bei 3';
    klick('ob:n:4');
    return !da() || 'steht auch bei 4';
  }));
  t('Fortgeschrittene bekommen kein „empfohlen" bei den Tagen', () => mitOnboard(() => {
    klick('ob:erf:fortgeschritten'); klick('ob:next');
    return !app.querySelector('.ob-empf') || 'Empfehlung steht trotzdem da';
  }));
  const empfBei = (akt) => { const b = app.querySelector('[data-act="' + akt + '"]');
    return !!(b && b.querySelector('.ob-empf')); };
  t('Anfaenger: Wenig Volumen und Aufwaermsatz empfohlen, Aufwaermsatz vorausgewaehlt', () => mitOnboard(() => {
    obDraft.warm = false;
    klick('ob:erf:anfaenger');
    if(!obDraft.warm) return 'Aufwaermsatz nicht vorausgewaehlt';
    obStep = 4; renderOnboard();
    if(!empfBei('ob:vol:low')) return 'Wenig Volumen nicht empfohlen';
    if(empfBei('ob:vol:high') || empfBei('ob:vol:viel')) return 'falsche Option empfohlen';
    return !!app.querySelector('.ob-warm .ob-empf') || 'Aufwaermsatz nicht empfohlen';
  }));
  t('Erfahren: Viel Volumen empfohlen, Aufwaermsatz nicht vorausgewaehlt', () => mitOnboard(() => {
    obDraft.warm = false;
    klick('ob:erf:erfahren');
    if(obDraft.warm) return 'Aufwaermsatz wurde vorausgewaehlt';
    obStep = 4; renderOnboard();
    if(!empfBei('ob:vol:viel') || empfBei('ob:vol:low')) return 'falsche Stufe empfohlen';
    return !!app.querySelector('.ob-warm .ob-empf') || 'Aufwaermsatz nicht empfohlen';
  }));
  t('Ohne Namen kein Plan, das Feld wird rot', () => mitOnboard(() => {
    obDraft.name = ''; obStep = OB_LAST; renderOnboard();
    app.querySelector('[data-act="ob:finish"]').click();
    if(programs.length) return 'Plan wurde trotzdem gebaut';
    if(view !== 'onboard') return 'Assistent wurde verlassen';
    const f = document.getElementById('obName');
    if(!f.classList.contains('fehlt')) return 'Feld nicht markiert';
    if(getComputedStyle(f).borderTopColor === getComputedStyle(document.body).color) return 'kein roter Rahmen';
    f.value = 'Mein Plan'; f.dispatchEvent(new Event('input', {bubbles:true}));
    if(f.classList.contains('fehlt')) return 'Rot bleibt nach dem Tippen';
    app.querySelector('[data-act="ob:finish"]').click();
    return (programs.length === 1 && programs[0].name === 'Mein Plan') || 'mit Namen kein Plan: ' + programs.length;
  }));
  t('Nur Leerzeichen gelten nicht als Name', () => mitOnboard(() => {
    obDraft.name = '   '; obStep = OB_LAST; renderOnboard();
    app.querySelector('[data-act="ob:finish"]').click();
    return programs.length === 0 || 'Plan mit leerem Namen gebaut';
  }));
  /* Keine untere Leiste im Assistenten -> die Knoepfe sitzen weiter unten als im
     Essens-Assistenten, und trotzdem scrollt die Seite nicht. */
  t('Trainings-Assistent: Knoepfe weiter unten, Seite scrollt nicht', () => mitOnboard(() => {
    obStep = 2; view = 'onboard'; render();
    if(!document.body.classList.contains('setup')) return 'body.setup fehlt';
    const seite = app.querySelector('.kob-seite'), nav = app.querySelector('.kob-nav');
    const luft = innerHeight - nav.getBoundingClientRect().bottom;
    if(luft > 60) return 'unter den Knoepfen noch ' + Math.round(luft) + ' px frei';
    if(luft < 0) return 'Knoepfe ragen unten raus: ' + Math.round(luft);
    const sc = document.scrollingElement;
    return sc.scrollHeight <= sc.clientHeight + 1 || 'Seite scrollt: ' + sc.scrollHeight + ' > ' + sc.clientHeight;
  }));



  // ================================================================ Aufraeumen
  sessions = SICHER.sessions; profile = SICHER.profile; settings = SICHER.settings;

  out.push('=== ' + ok + ' ok, ' + bad + ' fehlgeschlagen ===');
  const pre = document.createElement('pre');
  pre.id = 'testout';
  pre.textContent = out.filter(l => !l.startsWith('OK')).concat(
    '(' + ok + ' bestandene Prüfungen nicht einzeln aufgeführt)').join('\n');
  document.body.appendChild(pre);
})();
</script>
"""

html = (WORK / 'index.html').read_text(encoding='utf-8')

# ⚠️ sw.js laeuft NIE in dieser Seite -- ein Service Worker hat eine eigene Umgebung, und
# headless registriert ihn nicht. Sein Quelltext wird deshalb als Zeichenkette
# hereingereicht, damit die Pruefungen wenigstens den Weg von der Mitteilung ins Fenster
# nachlesen koennen. Das ist Lesen, kein Ausfuehren -- und es steht hier, damit niemand
# glaubt, der Service Worker sei mitgeprueft.
SW_TXT = (WORK / 'sw.js').read_text(encoding='utf-8')
SW_BLOCK = '<script>window.SW_QUELLE = ' + json.dumps(SW_TXT) + ';</script>' + chr(10)

# Und derselbe Weg fuer die .sql-Dateien (02.09.2026, Funde 6 und 9). Die App ruft
# Datenbank-Funktionen ueber ihren Namen -- eine Zeichenkette, die niemand prueft. Zwei
# davon standen in keiner .sql dieses Ordners, und beide Male ist die Folge still: 404,
# und die App macht daraus "Name ist frei" bzw. "halb geloescht". Hier kommt der Text
# herein, damit die Pruefung Aufruf gegen Definition halten kann.
SQL_TXT = {f.name: f.read_text(encoding='utf-8') for f in sorted(WORK.glob('supabase-*.sql'))}
SQL_BLOCK = '<script>window.SQL_QUELLEN = ' + json.dumps(SQL_TXT) + ';</script>' + chr(10)

# ⚠️ Und derselbe Weg fuer die App selbst. Grund (27.08.2026, dreimal an einem Abend
# passiert): eine Pruefung, die `document.documentElement.innerHTML` durchsucht, findet dort
# AUCH SICH SELBST -- die Pruefungen stehen ja mit im Dokument. Zweimal war eine Pruefung
# deshalb gruen, obwohl der gepruefte Aufruf gar nicht mehr dastand, und einmal rot, obwohl
# nichts kaputt war. APP_QUELLE ist der Quelltext OHNE die Pruefungen.
# ⚠️ `</script>` im Text beendet das umgebende Skript-Tag, egal ob es in Anfuehrungszeichen
# steht — der HTML-Parser sieht die Zeichenkette gar nicht. `<\/` ist in JavaScript dasselbe
# Zeichenpaar, fuer den Parser aber kein Ende. Ohne das war APP_QUELLE schlicht nicht da.
APP_BLOCK = ('<script>window.APP_QUELLE = ' + json.dumps(html).replace('</', r'<\/')
             + ';</script>' + chr(10))
(WORK / 'test.html').write_text(html + SW_BLOCK + SQL_BLOCK + APP_BLOCK + TESTS, encoding='utf-8')

# ⚠️ Zeitbudget grosszuegig: virtuelle Zeit kostet keine echte, ein groesseres
# Budget also nichts ausser Luft nach oben. In angel-log hat ein zu knappes
# Budget am 10.08.2026 vier Laeufe ohne Ergebnis abbrechen lassen.
r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox',
                    '--virtual-time-budget=45000', '--allow-file-access-from-files',
                    '--dump-dom', (WORK / 'test.html').as_uri()],
                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
m = re.search(r'<pre id="testout">(.*?)</pre>', r.stdout, re.S)
if not m:
    # ⚠️ Die Ausgabe enthaelt Umlaute; die Windows-Konsole laeuft per Vorgabe auf
    # cp1252. Ohne dieses Ersetzen stirbt die FEHLERMELDUNG selbst an einem
    # UnicodeEncodeError und verdeckt genau das, was man sehen muesste.
    def zeigen(s):
        enc = sys.stdout.encoding or 'utf-8'
        print(s.encode(enc, errors='replace').decode(enc, errors='replace'))
    zeigen('Kein Ergebnis. Chrome-Ausgabe (Ende):')
    zeigen(r.stdout[-3000:]); zeigen(r.stderr[-3000:]); sys.exit(1)
txt = m.group(1).replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
enc = sys.stdout.encoding or 'utf-8'
print(txt.encode(enc, errors='replace').decode(enc, errors='replace'))
js_ok = ', 0 fehlgeschlagen' in txt

# ---------------------------------------------------------------------------
# 🗑️ 30.11.2026 (v0.129): Hier liefen die Datenschutz-Pruefung, ihre Gegenprobe, die
# Arbeitsbaum-Probe und die Hook-Gegenprobe aus dem Vault. Die Datenschutzerklaerung ist
# raus, Karls Ansage: „ne fick den datenschutz das kann auch erstmal völlig raus die app ist
# für privaten gebrauch". Ohne Erklaerung gibt es nichts mehr, wogegen geprueft wird.
ds_ok = True

sys.exit(0 if (js_ok and ds_ok) else 1)
