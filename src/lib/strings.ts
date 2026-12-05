// Text used across the whole site, in Romanian. Page-specific text lives in each page.

export const strings = {
  // The brand name is still open. Change it here only.
  siteName: "Antrenori",
  siteTagline: "Rezervă un antrenor personal, față în față",

  meta: {
    title: "Antrenori: găsește și rezervă un antrenor personal",
    description:
      "Găsește un antrenor aprobat pentru fotbal 1v1, tenis, padel, baschet 1v1, tenis de masă sau biliard, alege ora și rezervă direct din aplicație.",
  },

  hero: {
    title: "Găsește antrenorul potrivit și rezervă o oră",
    text: "Antrenori aprobați de echipa noastră, cu prețuri, program și recenzii de la sportivi care s-au antrenat cu ei. Plătești antrenorul direct.",
    findTrainer: "Găsește un antrenor",
    becomeTrainer: "Devino antrenor",
  },

  sports: {
    title: "Sporturi",
    text: "Șase sporturi la lansare, în București și Cluj-Napoca.",
  },

  howItWorks: {
    title: "Cum funcționează",
    steps: [
      { title: "Caută", text: "Filtrează după sport, zonă și preț. Vezi profilul, prețul și recenziile." },
      { title: "Rezervă", text: "Alege o oră liberă din calendarul antrenorului și trimite cererea." },
      { title: "Antrenează-te", text: "Antrenorul confirmă, vorbiți în chat, iar după ședință lași o recenzie." },
    ],
  },

  footer: {
    note: "Proiect demonstrativ: datele sunt inventate și nu se fac plăți prin aplicație.",
    rights: "Toate drepturile rezervate.",
  },
} as const;
