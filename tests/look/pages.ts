// One page of each kind. Pages that share a layout look the same for every app,
// except for the app's brand, so each branded app has its own set. A new kind of
// page, or a new landing page, is added here.
export const landingPages = ["/discboard/", "/luxfidelium/"];

export const pages = [
  "/",
  ...landingPages,
  "/discboard/whats-new/",
  "/discboard/support/",
  "/discboard-privacy/",
  "/luxfidelium/whats-new/",
  "/luxfidelium/support/",
  "/luxfidelium-terms/",
  // An app with no brand yet, in the neutral studio look.
  "/cirth-privacy/",
  "/discboards/american-classical/",
];
