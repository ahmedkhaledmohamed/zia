// Parenting Assistant UI Generator
// Plain JS Figma plugin – no bundler needed.
// When run, it creates a page with 4 core screens:
//  - Home
//  - AI Chat
//  - Meal Planner
//  - Bedtime Routine

const PAGE_NAME = "Parenting Assistant UI (Generated)";

function getOrCreatePage() {
  const existing = figma.root.children.find(p => p.name === PAGE_NAME);
  if (existing) {
    figma.currentPage = existing;
    return existing;
  }
  const page = figma.createPage();
  page.name = PAGE_NAME;
  figma.currentPage = page;
  return page;
}

function createFrameBase(name, x, y) {
  const frame = figma.createFrame();
  frame.name = name;
  frame.resize(390, 844); // iPhone 15-ish
  frame.x = x;
  frame.y = y;
  frame.fills = [{ type: "SOLID", color: { r: 0.973, g: 0.976, b: 0.988 } }]; // bgSurface
  frame.cornerRadius = 40;
  frame.clipsContent = true;

  // Simple auto layout column: top-to-bottom
  frame.layoutMode = "VERTICAL";
  frame.primaryAxisSizingMode = "FIXED";
  frame.counterAxisSizingMode = "FIXED";
  frame.primaryAxisAlignItems = "MIN";
  frame.counterAxisAlignItems = "CENTER";
  frame.paddingTop = 24;
  frame.paddingBottom = 24;
  frame.paddingLeft = 20;
  frame.paddingRight = 20;
  frame.itemSpacing = 16;

  return frame;
}

function createTitle(frame, text) {
  const title = figma.createText();
  title.name = "Title";
  title.characters = text;
  title.fontSize = 24;
  title.fontName = { family: "Inter", style: "Bold" };
  title.fills = [{ type: "SOLID", color: { r: 0.067, g: 0.094, b: 0.153 } }]; // textPrimary
  frame.appendChild(title);
}

function createSubTitle(frame, text) {
  const sub = figma.createText();
  sub.name = "Subtitle";
  sub.characters = text;
  sub.fontSize = 14;
  sub.fontName = { family: "Inter", style: "Regular" };
  sub.fills = [{ type: "SOLID", color: { r: 0.38, g: 0.4, b: 0.45 } }]; // textSecondary
  sub.opacity = 0.9;
  frame.appendChild(sub);
}

function createButton(frame, label, accentColor) {
  const button = figma.createFrame();
  button.name = `Button / ${label}`;
  button.layoutMode = "HORIZONTAL";
  button.primaryAxisSizingMode = "AUTO";
  button.counterAxisSizingMode = "AUTO";
  button.primaryAxisAlignItems = "CENTER";
  button.counterAxisAlignItems = "CENTER";
  button.paddingLeft = 16;
  button.paddingRight = 16;
  button.paddingTop = 10;
  button.paddingBottom = 10;
  button.itemSpacing = 8;
  button.cornerRadius = 999;
  button.fills = [{ type: "SOLID", color: accentColor }];
  button.effects = [
    {
      type: "DROP_SHADOW",
      color: { r: 0, g: 0, b: 0, a: 0.1 },
      offset: { x: 0, y: 4 },
      radius: 8,
      spread: 0,
      visible: true,
      blendMode: "NORMAL"
    }
  ];

  const labelNode = figma.createText();
  labelNode.characters = label;
  labelNode.fontSize = 14;
  labelNode.fontName = { family: "Inter", style: "Medium" };
  labelNode.fills = [{ type: "SOLID", color: { r: 1, g: 1, b: 1 } }];
  button.appendChild(labelNode);

  frame.appendChild(button);
  return button;
}

function createCard(frame, titleText, bodyText) {
  const card = figma.createFrame();
  card.name = `Card / ${titleText}`;
  card.layoutMode = "VERTICAL";
  card.primaryAxisSizingMode = "AUTO";
  card.counterAxisSizingMode = "AUTO";
  card.primaryAxisAlignItems = "MIN";
  card.counterAxisAlignItems = "MIN";
  card.paddingLeft = 16;
  card.paddingRight = 16;
  card.paddingTop = 14;
  card.paddingBottom = 14;
  card.itemSpacing = 4;
  card.cornerRadius = 16;
  card.fills = [{ type: "SOLID", color: { r: 1, g: 1, b: 1 } }];
  card.strokes = [{ type: "SOLID", color: { r: 0.89, g: 0.9, b: 0.93 } }];
  card.strokeWeight = 1;
  card.effects = [
    {
      type: "DROP_SHADOW",
      color: { r: 0, g: 0, b: 0, a: 0.05 },
      offset: { x: 0, y: 2 },
      radius: 4,
      spread: 0,
      visible: true,
      blendMode: "NORMAL"
    }
  ];

  const title = figma.createText();
  title.characters = titleText;
  title.fontSize = 16;
  title.fontName = { family: "Inter", style: "Medium" };
  title.fills = [{ type: "SOLID", color: { r: 0.067, g: 0.094, b: 0.153 } }];

  const body = figma.createText();
  body.characters = bodyText;
  body.fontSize = 13;
  body.fontName = { family: "Inter", style: "Regular" };
  body.fills = [{ type: "SOLID", color: { r: 0.38, g: 0.4, b: 0.45 } }];
  body.opacity = 0.95;

  card.appendChild(title);
  card.appendChild(body);

  frame.appendChild(card);
  return card;
}

function buildHomeScreen(page, accentColor) {
  const frame = createFrameBase("Home", 0, 0);

  createTitle(frame, "Parenting Assistant");
  createSubTitle(frame, "What do you want help with today?");

  createButton(frame, "Meal Planning", accentColor);
  createButton(frame, "Bedtime Routine", { r: 0.55, g: 0.4, b: 0.89 });
  createButton(frame, "Household Tasks", { r: 0.1, g: 0.75, b: 0.4 });

  createCard(frame, "This week", "You have 3 saved meal plans and 2 bedtime routines.");

  page.appendChild(frame);
}

function buildChatScreen(page, accentColor) {
  const frame = createFrameBase("AI Chat", 420, 0);

  createTitle(frame, "AI Chat");
  createSubTitle(frame, "Ask anything about meals, routines, or daily chaos.");

  // Chat bubbles
  const userBubble = figma.createFrame();
  userBubble.name = "Bubble / User";
  userBubble.layoutMode = "VERTICAL";
  userBubble.primaryAxisSizingMode = "AUTO";
  userBubble.counterAxisSizingMode = "AUTO";
  userBubble.paddingLeft = 12;
  userBubble.paddingRight = 12;
  userBubble.paddingTop = 8;
  userBubble.paddingBottom = 8;
  userBubble.cornerRadius = 16;
  userBubble.fills = [{ type: "SOLID", color: accentColor }];
  userBubble.counterAxisAlignItems = "MAX";

  const userText = figma.createText();
  userText.characters = "Can you plan 3 easy dinners for this week?";
  userText.fontSize = 14;
  userText.fontName = { family: "Inter", style: "Medium" };
  userText.fills = [{ type: "SOLID", color: { r: 1, g: 1, b: 1 } }];
  userBubble.appendChild(userText);
  frame.appendChild(userBubble);

  const botBubble = figma.createFrame();
  botBubble.name = "Bubble / Assistant";
  botBubble.layoutMode = "VERTICAL";
  botBubble.primaryAxisSizingMode = "AUTO";
  botBubble.counterAxisSizingMode = "AUTO";
  botBubble.paddingLeft = 12;
  botBubble.paddingRight = 12;
  botBubble.paddingTop = 8;
  botBubble.paddingBottom = 8;
  botBubble.cornerRadius = 16;
  botBubble.fills = [{ type: "SOLID", color: { r: 1, g: 1, b: 1 } }];
  botBubble.strokes = [{ type: "SOLID", color: { r: 0.89, g: 0.9, b: 0.93 } }];
  botBubble.strokeWeight = 1;

  const botText = figma.createText();
  botText.characters = "Sure — I'll suggest 3 dinners tailored to your family and allergies.";
  botText.fontSize = 14;
  botText.fontName = { family: "Inter", style: "Regular" };
  botText.fills = [{ type: "SOLID", color: { r: 0.067, g: 0.094, b: 0.153 } }];
  botBubble.appendChild(botText);
  frame.appendChild(botBubble);

  page.appendChild(frame);
}

function buildMealPlannerScreen(page, accentColor) {
  const frame = createFrameBase("Meal Planner", 840, 0);

  createTitle(frame, "Meal Planner");
  createSubTitle(frame, "This week's dinners");

  createCard(frame, "Monday — One-pot chicken & rice", "20 min · Kid-friendly · Uses pantry basics.");
  createCard(frame, "Wednesday — Lentil pasta with veggies", "High protein · One pan · Halal-friendly.");
  createCard(frame, "Friday — Sheet-pan salmon & potatoes", "Hands-off · 30 min total time.");

  createButton(frame, "Generate Grocery List", accentColor);

  page.appendChild(frame);
}

function buildRoutineScreen(page, accentColor) {
  const frame = createFrameBase("Bedtime Routine", 1260, 0);

  createTitle(frame, "Bedtime Routine");
  createSubTitle(frame, "Calm 45-minute routine for 4-year-olds");

  createCard(frame, "6:30 – Wind down", "Screens off, quiet play, dim lights.");
  createCard(frame, "7:00 – Bathroom & pajamas", "Toothbrushing, toilet, cozy PJs.");
  createCard(frame, "7:15 – Story time", "Pick 2 short books or 1 longer one.");
  createCard(frame, "7:30 – Lights out", "Consistent goodnight ritual and song.");

  createButton(frame, "Save as Routine", accentColor);

  page.appendChild(frame);
}

async function loadFonts() {
  await figma.loadFontAsync({ family: "Inter", style: "Regular" }).catch(() => {});
  await figma.loadFontAsync({ family: "Inter", style: "Medium" }).catch(() => {});
  await figma.loadFontAsync({ family: "Inter", style: "Bold" }).catch(() => {});
}

async function run() {
  await loadFonts();

  const page = getOrCreatePage();

  // Clear page if you want a fresh regen:
  for (const node of [...page.children]) {
    if (node.type === "FRAME" && (node.name === "Home" || node.name === "AI Chat" || node.name === "Meal Planner" || node.name === "Bedtime Routine")) {
      node.remove();
    }
  }

  const accentColor = { r: 0.145, g: 0.388, b: 0.933 }; // ~#2563EB

  buildHomeScreen(page, accentColor);
  buildChatScreen(page, accentColor);
  buildMealPlannerScreen(page, accentColor);
  buildRoutineScreen(page, accentColor);

  figma.notify("Parenting Assistant UI generated ✅");
  figma.closePlugin();
}

// Handle both default run and relaunch command
if (figma.command === "generate-ui" || figma.command === "") {
  run();
} else {
  run();
}
