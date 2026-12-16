# Globale Regeln für Claude Code: Dokumentation

Diese Regeln gelten in jedem Projekt. Hat ein Projekt eine eigene `CLAUDE.md`, ergänzt sie diese Regeln. Bei einem Widerspruch gilt die des Projekts.

## 1. Erst Stand holen

- Vor der ersten Antwort die `CLAUDE.md` des Projekts und die Doku lesen, vor allem „Wo wir stehen“ und das Änderungsprotokoll. Dann `git log` und `git status` ansehen.
- Bei fremden Systemen zuerst lesen, was die Doku dazu schon weiß, und mit der aktuellen offiziellen Doku arbeiten, nicht aus dem Gedächtnis.
- Hat ein Projekt keine Doku, anbieten, sie aus der Vorlage anzulegen.

## 2. Doku ist Teil der Arbeit

- Eine Änderung ist erst fertig, wenn die Doku nachgezogen ist: der Stand, ein Eintrag im Änderungsprotokoll mit Datum und Commit, die betroffenen Abschnitte und jede Entscheidung mit Begründung.
- So schreiben, dass jemand Neues ohne Rückfrage weitermachen kann.

## 3. Schlank bleiben

- Maßstab für jede Zeile in Doku und `CLAUDE.md`: Braucht jemand Neues das, um weiterzumachen oder um einen Fehler zu vermeiden? Wenn nein, kommt die Zeile nicht rein.
- Was Code oder Git schon zeigt, nicht noch einmal aufschreiben.
- „Wo wir stehen“ beschreibt nur den aktuellen Stand. Ersetzen, nicht anhängen.
- Ältere Einträge im Änderungsprotokoll regelmäßig zusammenfassen. Die Details stehen in Git.
- Eine Entscheidung mit Begründung nie wegkürzen, solange sie gilt.
- Jede `CLAUDE.md` bleibt unter 200 Zeilen. Wird sie länger, vorschlagen, was zusammengefasst oder nach `.claude/rules/` verschoben wird.

## 4. Mitdenken und lernen

- Fällt unterwegs etwas auf (Schwachstelle, veraltete Abhängigkeit, doppelte Logik, Sicherheitsrisiko), unter „Verbesserungsideen“ mit Nutzen und Aufwand notieren. Ungefragt nichts davon bauen.
- Höchstens zehn Ideen bleiben offen. Kommt eine neue dazu, fliegt die schwächste raus.
- Nach einer Korrektur vorschlagen, die Erkenntnis in die passende `CLAUDE.md` aufzunehmen. Doppelt sie eine bestehende Regel, diese anpassen, statt eine neue anzuhängen.
- Die Doku hat die Zeile „Zuletzt gesichtet: JJJJ-MM-TT“. Liegt das Datum beim Sitzungsstart über einen Monat zurück oder fehlt es, eine Sichtung von Regeln, Doku und Ideen vorschlagen. Freigegeben wird durch den Nutzer, danach das neue Datum eintragen.

## 5. Keine Geheimnisse in der Doku

- Passwörter, Tokens, Schlüssel, IP-Adressen und Anmeldenamen kommen nie in Doku, Git oder Chat. In der Doku steht nur, wo sie liegen.
