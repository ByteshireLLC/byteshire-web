// What the home page says and shows about each app, in home page order: the widest
// audience first. The concepts under /concepts/home/ use the same list.
import { getCollection, getEntry } from "astro:content";
import discboardPhone from "../assets/apps/discboard/captures/iphone-gravity.jpg";
import luxPhone from "../assets/apps/luxfidelium/captures/iphone-pray.jpg";
import cirthPhone from "../assets/apps/cirth/captures/iphone-reading.jpg";
import gravitasPhone from "../assets/apps/gravitas/captures/iphone-gargantua.jpg";

const icons = import.meta.glob<{ default: ImageMetadata }>("../assets/apps/*/icon.jpg", { eager: true });
const shown = [
  { id: "discboard", line: "Your albums, laid out like records on the floor.", phone: discboardPhone, alt: "Discboard on iPhone: album covers scattered across a board" },
  { id: "cirth", line: "One Markdown editor for writers and coders alike.", phone: cirthPhone, alt: "Cirth on iPhone, showing a formatted Markdown document" },
  { id: "gravitas", line: "Build your own black hole.", phone: gravitasPhone, alt: "Gravitas on iPhone: a glowing black hole above sliders for mass, spin, accretion and distance" },
  { id: "luxfidelium", line: "Prayer that keeps your place.", phone: luxPhone, alt: "Lux Fidelium on iPhone: a prayer in large type with one Continue button" },
];
const missing = (await getCollection("apps", (app) => app.data.landingPage)).filter((app) => !shown.some(({ id }) => id === app.id));
if (missing.length) throw new Error(`src/lib/homeapps.ts has no home page entry for ${missing.map((app) => app.id).join(", ")}`);

export const homeApps = await Promise.all(
  shown.map(async (app) => ({ ...app, data: (await getEntry("apps", app.id))!.data, icon: icons[`../assets/apps/${app.id}/icon.jpg`].default })),
);
