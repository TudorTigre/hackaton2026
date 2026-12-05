// The 6 sports at launch. Coaches pick from these; the slugs are stored in the database.
export type Sport = {
  slug: string;
  nameRo: string;
  /** Short label shown in the tile badge. */
  badge: string;
};

export const SPORTS: Sport[] = [
  { slug: "fotbal-1v1", nameRo: "Fotbal 1v1", badge: "F" },
  { slug: "tenis", nameRo: "Tenis", badge: "T" },
  { slug: "padel", nameRo: "Padel", badge: "P" },
  { slug: "baschet-1v1", nameRo: "Baschet 1v1", badge: "B" },
  { slug: "tenis-de-masa", nameRo: "Tenis de masă", badge: "TM" },
  { slug: "biliard", nameRo: "Biliard", badge: "Bi" },
];
