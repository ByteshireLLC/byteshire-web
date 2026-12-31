// What both home page concepts say and show about each app, in home page order.
// Goes away with the concepts once one is picked.
import { getEntry } from "astro:content";
import discboardPhone from "../assets/apps/discboard/captures/iphone-gravity.jpg";
import luxPhone from "../assets/apps/luxfidelium/captures/iphone-pray.jpg";
import cirthPhone from "../assets/apps/cirth/captures/iphone-reading.jpg";
import gravitasPhone from "../assets/apps/gravitas/captures/iphone-gargantua.jpg";

const icons = import.meta.glob<{ default: ImageMetadata }>("../assets/apps/*/icon.jpg", { eager: true });
const shown = [
  { id: "discboard", line: "Your albums, laid out like records on the floor.", phone: discboardPhone, alt: "Discboard on iPhone: album covers scattered across a board" },
  { id: "luxfidelium", line: "Prayer that keeps your place.", phone: luxPhone, alt: "Lux Fidelium on iPhone: a prayer in large type with one Continue button" },
  { id: "cirth", line: "One Markdown editor for writers and coders alike.", phone: cirthPhone, alt: "Cirth on iPhone, showing a formatted Markdown document" },
  { id: "gravitas", line: "Build your own black hole.", phone: gravitasPhone, alt: "Gravitas on iPhone: a glowing black hole above sliders for mass, spin, accretion and distance" },
];
export const homeApps = await Promise.all(
  shown.map(async (app) => ({ ...app, data: (await getEntry("apps", app.id))!.data, icon: icons[`../assets/apps/${app.id}/icon.jpg`].default })),
);
