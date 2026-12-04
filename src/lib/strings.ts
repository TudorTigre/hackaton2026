// All user-facing text, in Romanian (SPEC.md section 6: one file of strings).

export const strings = {
  // The brand name is still open (SPEC.md, open question 1). Change it here only.
  siteName: "Antrenori",
  siteTagline: "Antrenori de sport verificați, față în față, în toată România",

  meta: {
    title: "Antrenori: găsește-ți antrenorul de sport",
    description:
      "Găsește un antrenor verificat pentru fotbal 1v1, tenis, padel, baschet 1v1, tenis de masă sau biliard. Sesiuni față în față, în orașul tău.",
  },

  comingSoon: "În curând",

  hero: {
    title: "Găsește antrenorul potrivit pentru sportul tău",
    text: "Antrenori aprobați de echipa noastră, cu premii sportive verificate. Te antrenezi față în față, pe teren, la masă sau la club, aproape de tine.",
    findTrainer: "Găsește-ți antrenorul",
    becomeTrainer: "Devino antrenor",
  },

  sports: {
    title: "Sporturi",
    text: "Șase sporturi la lansare. Toate sesiunile sunt față în față.",
  },

  howItWorks: {
    title: "Cum funcționează",
    steps: [
      {
        title: "Caută",
        text: "Alege sportul, nivelul și orașul. Vezi antrenorii aprobați din zona ta.",
      },
      {
        title: "Trimite o cerere",
        text: "Propune până la trei variante de zi și oră și scrie un scurt mesaj.",
      },
      {
        title: "Antrenează-te",
        text: "Când antrenorul acceptă, primiți datele de contact și vă vedeți față în față.",
      },
    ],
  },

  footer: {
    note: "Toate sesiunile au loc față în față. Platforma nu percepe comisioane în prima versiune.",
    rights: "Toate drepturile rezervate.",
  },
} as const;
