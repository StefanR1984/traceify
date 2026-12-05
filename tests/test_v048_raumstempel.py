"""0.48.0: Raumstempel – Raumnummern nach Mehrheit im Plan, Raumnamen, abgekürztes „…r.“."""
from traceify.core.lexicon import Lexicon, correct, fix_room_codes
from traceify.core.model import Text


def _t(s):
    return Text(s, (0, 0), 10, 0.0)


def test_raumnummer_nach_mehrheit():
    tt = [_t(s) for s in ("0201-01-03001", "0201-02-", "0201-03-03015 Flur", "0202-01-03048",
                          "9201-03-03015", "201-02-05011", "0202-01-", "0202-01-0404", "1.95⁵", "2023-01-05")]
    fix_room_codes(tt)
    got = [t.text for t in tt]
    assert got[4] == "0201-03-03015" and got[5] == "0201-02-05011"
    assert got[:4] == ["0201-01-03001", "0201-02-", "0201-03-03015 Flur", "0202-01-03048"]
    assert got[8:] == ["1.95⁵", "2023-01-05"]          # Maße und seltene Präfixe bleiben


def test_raumnummer_ohne_mehrheit_unveraendert():
    tt = [_t("9201-03-03015"), _t("0201-01-")]
    fix_room_codes(tt)
    assert [t.text for t in tt] == ["9201-03-03015", "0201-01-"]


def test_abkuerzung_und_raumnamen():
    lex = Lexicon()
    assert correct("Waschr", lex, sure=True)[0] == "Waschr."
    assert correct("Putzr", lex, sure=True)[0] == "Putzr."
    assert correct("Lager", lex, sure=True)[0] == "Lager"
    assert correct("Waschr.", lex, sure=True)[0] == "Waschr."
    assert correct("Lehrmitielraum", lex)[0] == "Lehrmittelraum"
    assert correct("0201-03-04026 Großraumburo", lex, sure=True)[0] == "0201-03-04026 Großraumbüro"


def test_raumstempel_leerzeichen_und_i_t():
    """0.48.5: „1.11VSA“ → „1.11 VSA“, „1.08 TRH2“ → „1.08 TRH 2“; „OG1“ im Plankopf bleibt. i/t ist eine
    Formverwechslung („Lehrmitielraum“, „Letterraum“)."""
    from traceify.core.lexicon import Lexicon, correct, room_spacing
    assert room_spacing("1.11VSA") == "1.11 VSA" and room_spacing("1.08 TRH2") == "1.08 TRH 2"
    assert room_spacing("0.21aWC") == "0.21a WC"
    for t in ("OG1", "Grundriss OG1", "0.21a Flur", "2.38", "1.11 VSA", "2.24 IT"):
        assert room_spacing(t) == t
    lx = Lexicon()
    assert correct("Lehrmitielraum", lx, sure=True)[0] == "Lehrmittelraum"
    assert correct("Letterraum", lx, sure=True)[0] == "Leiterraum"
    assert correct("Mitte", lx, sure=True)[0] == "Mitte"
