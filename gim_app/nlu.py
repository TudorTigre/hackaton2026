"""Înțelegerea mesajelor atletului (NLU) pentru asistentul GIM.

1. Clasificator Naive Bayes multinomial, scris de la zero: din frazele de antrenament de mai jos
   învață ce cuvinte (și perechi de cuvinte) apar la fiecare intenție, apoi pentru un mesaj nou
   calculează probabilitatea fiecărei intenții. Antrenarea durează milisecunde, predicția O(cuvinte).
2. Recunoașterea entităților (sport, oraș): potrivire exactă pe sinonime, apoi fuzzy cu
   distanța Damerau–Levenshtein, ca „fotbl” sau „Timisora” să fie înțelese.
"""
import math
import re
from collections import Counter, defaultdict

from data import SPORTS
from textutil import bigrams, damerau, norm, tokens, typo_budget

TRAINING = {
    "start": ["vreau sa incep sa fac sport", "caut un antrenor ca sa incep", "nu stiu ce sport sa aleg", "vreau sa ma misc mai mult", "as vrea sa invat un sport nou", "vreau sa incep handbal", "vreau sa ma apuc de alergare", "vreau sa fac sport de placere", "as vrea sa incerc escalada", "vreau sa incep yoga",
              "vreau sa incep un sport", "as vrea sa ma apuc de sport", "caut un sport nou", "vreau sa fac miscare",
              "nu am mai facut sport niciodata", "vreau sa invat sa joc tenis", "vreau sa ma apuc de box",
              "as vrea un hobby sportiv", "vreau sa incep sala", "caut antrenor pentru incepatori",
              "vreau lectii de inot", "vreau sa joc fotbal", "vreau sa invat padel", "ma intereseaza voleiul"],
    "slabit": ["vreau sa pierd in greutate", "am 15 kilograme in plus", "vreau sa scap de burta", "vreau sa ajung la greutatea ideala", "vreau sa slabesc pana in vara", "sunt supraponderal si vreau sa slabesc", "vreau sa ard calorii", "vreau sa ma pun in forma si sa slabesc", "vreau sa slabesc sanatos",
              "vreau sa slabesc", "am cateva kilograme in plus", "vreau sa dau jos burta", "vreau sa scad in greutate",
               "vreau sa ard grasime", "vreau sa arat mai bine", "vreau sa slabesc 10 kg", "am luat in greutate",
               "vreau o silueta mai buna", "vreau sa ma tonifiez si sa slabesc", "dieta si sport pentru slabit"],
    "durere": ["ma doare cand alerg", "am dureri de spate cand stau mult", "ma doare genunchiul la scari", "am o durere in umar", "ma dor incheieturile", "ma doare mijlocul", "simt durere in calcai", "am dureri de cap dupa efort", "ma doare tendonul ahile", "ma doare soldul",
              "ma doare spatele", "am dureri de genunchi", "ma doare umarul cand ridic bratul", "am o durere la glezna",
               "ma doare gatul dupa antrenament", "simt un junghi in spate", "ma dor genunchii cand alerg",
               "am dureri lombare", "ma doare piciorul", "ma jeneaza umarul", "durere de spate de cateva saptamani",
               "ma doare cotul la tenis"],
    "recup": ["m am lovit la antrenament si vreau recuperare", "am avut operatie la umar", "sunt dupa o accidentare la glezna", "recuperare dupa ruptura musculara", "am fost operat de ligamente", "dupa accident vreau sa merg din nou normal", "mi am fracturat mana", "recuperare dupa protezare", "am avut o intindere musculara",
              "m am operat la genunchi", "am avut o operatie de ligamente", "recuperare dupa accidentare",
              "mi am rupt ligamentul incrucisat", "am avut o fractura", "recuperare dupa entorsa",
              "am avut o luxatie de umar", "recuperare dupa operatie de menisc", "m am accidentat la meci",
              "vreau sa revin dupa accidentare", "am iesit din ghips"],
    "perf": ["vreau sa devin profesionist", "vreau sa ma pregatesc pentru sezonul competitional", "vreau sa sar mai sus", "vreau sa alerg mai repede", "vreau sa imi cresc rezistenta pentru meciuri", "ma pregatesc pentru triatlon", "vreau sa intru in lot", "vreau sa imi imbunatatesc tehnica pentru concursuri", "vreau sa castig medalii",
              "vreau sa castig campionatul", "ma pregatesc pentru un concurs", "am un maraton in aprilie",
             "vreau sa fiu mai rapid in meci", "pregatire pentru competitie", "vreau performanta",
             "joc la nivel de club si vreau sa progresez", "am un turneu luna viitoare",
             "vreau sa ma calific la nationale", "vreau sa imi imbunatatesc timpul la 100 de metri"],
    "copil": ["copilul meu are 10 ani si vrea sport", "vreau un antrenor pentru fiul meu", "fiica mea are 7 ani", "sport pentru copii incepatori", "caut grupa de copii la inot", "copiii mei vor sa faca fotbal", "baiatul meu are probleme de postura", "vreau sa inscriu copilul la tenis", "nepotul meu vrea sa faca sport",
              "caut sport pentru copilul meu", "fiica mea vrea sa faca inot", "fiul meu are 8 ani si vrea fotbal",
              "antrenor pentru copii", "copilul meu e foarte energic", "baiatul meu vrea sa faca karate",
              "fetita mea vrea gimnastica", "sport pentru un copil de 6 ani", "vreau sa dau copilul la sport",
              "grupa de juniori"],
    "psy": ["am atacuri de panica inainte de meci", "nu dorm noaptea dinaintea concursului", "imi pierd increderea dupa o greseala", "am nevoie de ajutor pentru concentrare", "simt ca nu mai am chef de sport", "ma stresez foarte tare la meciuri", "am frica de esec", "vreau sa fiu mai calm in competitie", "am emotii la concursuri",
              "am emotii inainte de concurs", "ma blochez in meciuri importante", "simt presiune la competitii",
            "am anxietate la concurs", "imi pierd concentrarea in meci", "nu am motivatie la antrenamente",
            "mi e frica sa gresesc in joc", "stres inainte de competitie", "vreau sa lucrez la partea mentala",
            "ma enervez repede in teren"],
    "masaj": ["am picioarele obosite", "vreau un masaj sportiv", "ma simt tensionat dupa sala", "am noduri in muschi", "am muschii foarte tari dupa meci", "vreau relaxare musculara dupa antrenament", "am crampe in gambe", "vreau sa ma recuperez dupa un maraton", "am spatele incordat",
              "am muschii incordati", "am febra musculara", "vreau un masaj dupa antrenament", "ma simt obosit dupa meci",
              "am contracturi in spate", "picioarele grele dupa alergare", "vreau sa ma relaxez muscular",
              "am crampe musculare", "imi trebuie un masaj de recuperare"],
}


class NaiveBayes:
    """P(intenție | mesaj) ∝ P(intenție) · Π P(cuvânt | intenție), calculat în logaritmi ca să nu iasă 0."""

    def __init__(self, data: dict[str, list[str]], alpha: float = 0.5):
        self.alpha = alpha                                      # netezire Laplace: niciun cuvânt nu are probabilitate 0
        self.counts = defaultdict(Counter)
        self.docs = Counter()
        for label, phrases in data.items():
            for p in phrases:
                self.docs[label] += 1
                self.counts[label].update(self.features(p))
        self.vocab = {w for c in self.counts.values() for w in c}
        self.total = {label: sum(c.values()) for label, c in self.counts.items()}
        self.n_docs = sum(self.docs.values())

    @staticmethod
    def features(text: str) -> list[str]:
        """Cuvinte + perechi de cuvinte + bucăți de 4 litere din fiecare cuvânt.
        Bucățile („^dur”, „urer”) ajută la forme pe care modelul nu le-a văzut („durerile”, „dureroasă”)."""
        toks = tokens(text)
        grams = [w[i:i + 4] for t in toks for w in [f"^{t}$"] for i in range(len(w) - 3)]
        return toks + bigrams(toks) + grams

    def predict(self, text: str) -> tuple[str | None, float]:
        feats = [f for f in self.features(text) if f in self.vocab]
        if not feats:                                           # niciun cuvânt cunoscut → nu ghicim
            return None, 0.0
        V = len(self.vocab)
        logp = {}
        for label in self.counts:
            lp = math.log(self.docs[label] / self.n_docs)
            for f in feats:
                lp += math.log((self.counts[label][f] + self.alpha) / (self.total[label] + self.alpha * V))
            logp[label] = lp
        # Naive Bayes presupune cuvintele independente, așa că își exagerează încrederea (99,99%).
        # Împărțim la o „temperatură” care crește cu numărul de trăsături: clasamentul rămâne identic,
        # dar procentele devin realiste (calibrare).
        temp = math.sqrt(len(feats))
        m = max(logp.values())                                  # softmax stabil numeric
        exp = {k: math.exp((v - m) / temp) for k, v in logp.items()}
        z = sum(exp.values())
        best = max(exp, key=exp.get)
        return best, exp[best] / z


MODEL = NaiveBayes(TRAINING)

INTENT_NAMES = {"start": "începi un sport", "slabit": "slăbit", "durere": "durere", "recup": "recuperare",
                "perf": "performanță", "copil": "sport pentru copil", "psy": "partea mentală", "masaj": "recuperare musculară"}


def classify(text: str, threshold: float = 0.45):
    """Intenția și încrederea. Sub prag, întoarce None ca asistentul să ceară clarificări."""
    label, p = MODEL.predict(text)
    return (label, p) if label and p >= threshold else (None, p)


# ---------- entități: sport ----------

_ALIASES = [(norm(a), label, dom) for label, aliases, dom in SPORTS for a in aliases.split(",")]
_ALIASES.sort(key=lambda x: len(x[0]), reverse=True)


def find_sport(text: str):
    """(nume sport, domeniu din platformă sau None). Exact, apoi cu greșeli de scriere."""
    n = norm(text)
    for alias, label, dom in _ALIASES:                          # cel mai lung sinonim întâi: „tenis de masa” > „tenis”
        if re.search(r"(^|[^a-z0-9])" + re.escape(alias), n):
            return label, dom or None
    words = re.findall(r"[a-z0-9]+", n)
    best = None
    for alias, label, dom in _ALIASES:
        size = alias.count(" ") + 1
        k = typo_budget(alias.replace(" ", ""))
        if k == 0:
            continue
        for i in range(len(words) - size + 1):
            d = damerau(" ".join(words[i:i + size]), alias, k)
            if d <= k and (best is None or d < best[0]):
                best = (d, label, dom or None)
    return (best[1], best[2]) if best else None


def cross_validate() -> float:
    """Validare „leave-one-out”: antrenăm fără o frază și verificăm dacă modelul o ghicește.
    Măsoară cât de bine generalizează modelul pe fraze pe care nu le-a văzut."""
    correct = total = 0
    for label, phrases in TRAINING.items():
        for i, phrase in enumerate(phrases):
            train = {l: [x for j, x in enumerate(ps) if not (l == label and j == i)] for l, ps in TRAINING.items()}
            pred, _ = NaiveBayes(train).predict(phrase)
            correct += pred == label
            total += 1
    return round(100 * correct / total, 1)


CV_ACCURACY = cross_validate()
