// Parenting Assistant UI Generator
// Plain JS Figma plugin – no bundler needed.
// When run, it creates or updates:
//
// 1) A page "Parenting Assistant UI (Generated)" with 5 core screens:
//    - Home
//    - AI Chat
//    - Meal Planner
//    - Bedtime Routine
//    - Weekly Chore Chart
//
// 2) A page "Parenting Assistant – Design System" with basic wireframe components:
//    - Buttons (primary / secondary / ghost)
//    - Cards (meal card, routine card, chore card)
//    - Chat bubbles (user / assistant)

const APP_PAGE_NAME = "Parenting Assistant UI (Generated)";
const DS_PAGE_NAME = "Parenting Assistant – Design System";

async function loadFonts() {
  await figma.loadFontAsync({ family: "Inter", style: "Regular" }).catch(() => {});
  await figma.loadFontAsync({ family: "Inter", style: "Medium" }).catch(() => {});
  await figma.loadFontAsync({ family: "Inter", style: "Bold" }).catch(() => {});
}

// ------------------------------
// Helpers: pages
// ------------------------------

function getOrCreatePage(name) {
  const existing = figma.root.children.find(p => p.name === name);
  if (existing) {
    return existing;
  }
  const page = figma.createPage();
  page.name = name;
  return page;
}

// ------------------------------
// Helpers: base frame + text
// ------------------------------

function createFrameBase(name, x, y) {
  const frame = figma.createFrame();
  frame.name = name;
  frame.resize(390, 844); // iPhone 15-ish
  frame.x = x;
  frame.y = y;
  frame.fills = [{ type: "SOLID", color: { r: 0.973, g: 0.976, b: 0.988 } }]; // bgSurface-ish
  frame.cornerRadius = 40;
  frame.clipsContent = true;

  // Auto layout column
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
  title.fills = [{ type: "SOLID", color: { r: 0.067, g: 0.094, b: 0.153 } }]; // textPrimary-ish
  frame.appendChild(title);
}

function createSubTitle(frame, text) {
  const sub = figma.createText();
  sub.name = "Subtitle";
  sub.characters = text;
  sub.fontSize = 14;
  sub.fontName = { family: "Inter", style: "Regular" };
  sub.fills = [{ type: "SOLID", color: { r: 0.38, g: 0.4, b: 0.45 } }]; // textSecondary-ish
  sub.opacity = 0.9;
  frame.appendChild(sub);
}

// ------------------------------
// Helpers: button / card primitives
// ------------------------------

function createButtonNode(label, accentColor, variant = "primary") {
  const button = figma.createFrame();
  button.name = `Button / ${variant}`;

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

  if (variant === "primary") {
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
  } else if (variant === "secondary") {
    button.fills = [{ type: "SOLID", color: { r: 0.878, g: 0.929, b: 0.988 } }]; // accentSoft-ish
  } else {
    button.fills = [{ type: "SOLID", color: { r: 1, g: 1, b: 1, a: 0 } }]; // ghost
    button.strokes = [{ type: "SOLID", color: accentColor }];
    button.strokeWeight = 1;
  }

  const labelNode = figma.createText();
  labelNode.characters = label;
  labelNode.fontSize = 14;
  labelNode.fontName = { family: "Inter", style: "Medium" };
  labelNode.fills = [
    {
      type: "SOLID",
      color:
        variant === "primary"
          ? { r: 1, g: 1, b: 1 }
          : { r: 0.067, g: 0.094, b: 0.153 }
    }
  ];

  button.appendChild(labelNode);
  return button;
}

function createCardNode(titleText, bodyText, kind = "generic") {
  const card = figma.createFrame();
  card.name = `Card / ${kind}`;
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
  return card;
}

// ------------------------------
// Helpers: chat bubbles
// ------------------------------

function createChatBubbleNode(text, sender, accentColor) {
  const frame = figma.createFrame();
  frame.name = `Bubble / ${sender === "user" ? "User" : "Assistant"}`;
  frame.layoutMode = "VERTICAL";
  frame.primaryAxisSizingMode = "AUTO";
  frame.counterAxisSizingMode = "AUTO";
  frame.paddingLeft = 12;
  frame.paddingRight = 12;
  frame.paddingTop = 8;
  frame.paddingBottom = 8;
  frame.cornerRadius = 16;

  if (sender === "user") {
    frame.fills = [{ type: "SOLID", color: accentColor }];
  } else {
    frame.fills = [{ type: "SOLID", color: { r: 1, g: 1, b: 1 } }];
    frame.strokes = [{ type: "SOLID", color: { r: 0.89, g: 0.9, b: 0.93 } }];
    frame.strokeWeight = 1;
  }

  const t = figma.createText();
  t.characters = text;
  t.fontSize = 14;
  t.fontName = { family: "Inter", style: sender === "user" ? "Medium" : "Regular" };
  t.fills = [
    {
      type: "SOLID",
      color: sender === "user" ? { r: 1, g: 1, b: 1 } : { r: 0.067, g: 0.094, b: 0.153 }
    }
  ];

  frame.appendChild(t);
  return frame;
}

// ------------------------------
// App screens (wireframes)
// ------------------------------

function buildHomeScreen(page, accentColor) {
  const frame = createFrameBase("Home", 0, 0);

  createTitle(frame, "Parenting Assistant");
  createSubTitle(frame, "What do you want help with today?");

  frame.appendChild(createButtonNode("Meal Planning", accentColor, "primary"));
  frame.appendChild(createButtonNode("Bedtime Routine", { r: 0.55, g: 0.4, b: 0.89 }, "secondary"));
  frame.appendChild(createButtonNode("Household Tasks", { r: 0.1, g: 0.75, b: 0.4 }, "secondary"));

  const summaryCard = createCardNode(
    "This week",
    "You have 3 saved meal plans and 2 bedtime routines.",
    "summary"
  );
  frame.appendChild(summaryCard);

  page.appendChild(frame);
}

function buildChatScreen(page, accentColor) {
  const frame = createFrameBase("AI Chat", 420, 0);

  createTitle(frame, "AI Chat");
  createSubTitle(frame, "Ask anything about meals, routines, or daily chaos.");

  const userBubble = createChatBubbleNode(
    "Can you plan 3 easy dinners for this week?",
    "user",
    accentColor
  );
  const assistantBubble = createChatBubbleNode(
    "Sure — I'll suggest 3 dinners tailored to your family and allergies.",
    "assistant",
    accentColor
  );

  frame.appendChild(userBubble);
  frame.appendChild(assistantBubble);

  page.appendChild(frame);
}

function buildMealPlannerScreen(page, accentColor) {
  const frame = createFrameBase("Meal Planner", 840, 0);

  createTitle(frame, "Meal planner");
  createSubTitle(frame, "This week's dinners");

  frame.appendChild(
    createCardNode(
      "Monday — One-pot chicken & rice",
      "20 min · Kid-friendly · Uses pantry basics.",
      "meal"
    )
  );
  frame.appendChild(
    createCardNode(
      "Wednesday — Lentil pasta with veggies",
      "High protein · One pan · Halal-friendly.",
      "meal"
    )
  );
  frame.appendChild(
    createCardNode(
      "Friday — Sheet-pan salmon & potatoes",
      "Hands-off · ~30 min total time.",
      "meal"
    )
  );

  frame.appendChild(createButtonNode("Generate grocery list", accentColor, "primary"));

  page.appendChild(frame);
}

function buildRoutineScreen(page, accentColor) {
  const frame = createFrameBase("Bedtime Routine", 1260, 0);

  createTitle(frame, "Bedtime routine");
  createSubTitle(frame, "Calm 45-minute routine for a 4-year-old.");

  frame.appendChild(
    createCardNode("6:30 – Wind down", "Screens off, quiet play, dim lights.", "routine")
  );
  frame.appendChild(
    createCardNode("7:00 – Bathroom & pajamas", "Toothbrushing, toilet, cozy PJs.", "routine")
  );
  frame.appendChild(
    createCardNode("7:15 – Story time", "Pick 2 short books or 1 longer one.", "routine")
  );
  frame.appendChild(
    createCardNode("7:30 – Lights out", "Consistent goodnight ritual and song.", "routine")
  );

  frame.appendChild(createButtonNode("Save as routine", accentColor, "primary"));

  page.appendChild(frame);
}

function buildChoresScreen(page, accentColor) {
  const frame = createFrameBase("Weekly Chore Chart", 1680, 0);

  createTitle(frame, "Weekly Chore Chart");
  createSubTitle(frame, "This week's household tasks");

  // Summary card
  const summaryCard = createCardNode(
    "This Week",
    "7 tasks across 3 days · 2 people involved",
    "summary"
  );
  frame.appendChild(summaryCard);

  // Day cards with task list
  frame.appendChild(
    createCardNode("Monday", "Kitchen cleanup (Mom, 15m) · Vacuum living room (Dad, 20m)", "chore")
  );
  frame.appendChild(
    createCardNode("Wednesday", "Bathroom cleaning (Mom, 25m) · Take out trash (Dad, 5m)", "chore")
  );
  frame.appendChild(
    createCardNode("Friday", "Laundry (Mom, 30m) · Mow lawn (Dad, 45m)", "chore")
  );

  frame.appendChild(createButtonNode("Save Schedule", accentColor, "primary"));
  frame.appendChild(createButtonNode("Regenerate Schedule", accentColor, "secondary"));

  page.appendChild(frame);
}

// ------------------------------
// Design System page (wireframes)
// ------------------------------

function buildDesignSystemPage(accentColor) {
  const page = getOrCreatePage(DS_PAGE_NAME);
  figma.currentPage = page;

  // Clear existing DS frames (but not other stuff if someone adds more later)
  for (const node of [...page.children]) {
    if (node.type === "FRAME" && (node.name === "Buttons" || node.name === "Cards" || node.name === "Chat")) {
      node.remove();
    }
  }

  // Buttons frame
  const buttonsFrame = figma.createFrame();
  buttonsFrame.name = "Buttons";
  buttonsFrame.layoutMode = "VERTICAL";
  buttonsFrame.primaryAxisSizingMode = "AUTO";
  buttonsFrame.counterAxisSizingMode = "AUTO";
  buttonsFrame.primaryAxisAlignItems = "MIN";
  buttonsFrame.counterAxisAlignItems = "MIN";
  buttonsFrame.itemSpacing = 12;
  buttonsFrame.paddingLeft = 24;
  buttonsFrame.paddingRight = 24;
  buttonsFrame.paddingTop = 24;
  buttonsFrame.paddingBottom = 24;
  buttonsFrame.fills = [{ type: "SOLID", color: { r: 0.973, g: 0.976, b: 0.988 } }];
  buttonsFrame.x = 0;
  buttonsFrame.y = 0;

  const primaryBtn = createButtonNode("Primary", accentColor, "primary");
  const secondaryBtn = createButtonNode("Secondary", accentColor, "secondary");
  const ghostBtn = createButtonNode("Ghost", accentColor, "ghost");

  buttonsFrame.appendChild(primaryBtn);
  buttonsFrame.appendChild(secondaryBtn);
  buttonsFrame.appendChild(ghostBtn);

  page.appendChild(buttonsFrame);

  // Cards frame
  const cardsFrame = figma.createFrame();
  cardsFrame.name = "Cards";
  cardsFrame.layoutMode = "VERTICAL";
  cardsFrame.primaryAxisSizingMode = "AUTO";
  cardsFrame.counterAxisSizingMode = "AUTO";
  cardsFrame.primaryAxisAlignItems = "MIN";
  cardsFrame.counterAxisAlignItems = "MIN";
  cardsFrame.itemSpacing = 12;
  cardsFrame.paddingLeft = 24;
  cardsFrame.paddingRight = 24;
  cardsFrame.paddingTop = 24;
  cardsFrame.paddingBottom = 24;
  cardsFrame.fills = [{ type: "SOLID", color: { r: 0.973, g: 0.976, b: 0.988 } }];
  cardsFrame.x = 480;
  cardsFrame.y = 0;

  const mealCard = createCardNode(
    "Meal card",
    "Title + metadata, used in Meal planner.",
    "meal"
  );
  const routineCard = createCardNode(
    "Routine card",
    "Step time + description, used in Bedtime routine.",
    "routine"
  );
  const choreCard = createCardNode(
    "Chore card",
    "Day + tasks with assignees, used in Weekly Chore Chart.",
    "chore"
  );

  cardsFrame.appendChild(mealCard);
  cardsFrame.appendChild(routineCard);
  cardsFrame.appendChild(choreCard);

  page.appendChild(cardsFrame);

  // Chat frame
  const chatFrame = figma.createFrame();
  chatFrame.name = "Chat";
  chatFrame.layoutMode = "VERTICAL";
  chatFrame.primaryAxisSizingMode = "AUTO";
  chatFrame.counterAxisSizingMode = "AUTO";
  chatFrame.primaryAxisAlignItems = "MIN";
  chatFrame.counterAxisAlignItems = "MIN";
  chatFrame.itemSpacing = 12;
  chatFrame.paddingLeft = 24;
  chatFrame.paddingRight = 24;
  chatFrame.paddingTop = 24;
  chatFrame.paddingBottom = 24;
  chatFrame.fills = [{ type: "SOLID", color: { r: 0.973, g: 0.976, b: 0.988 } }];
  chatFrame.x = 960;
  chatFrame.y = 0;

  const userBubble = createChatBubbleNode("User message", "user", accentColor);
  const assistantBubble = createChatBubbleNode("Assistant reply", "assistant", accentColor);

  chatFrame.appendChild(userBubble);
  chatFrame.appendChild(assistantBubble);

  page.appendChild(chatFrame);
}

// ------------------------------
// Main run
// ------------------------------

async function run() {
  await loadFonts();

  const accentColor = { r: 0.145, g: 0.388, b: 0.933 }; // ~#2563EB

  // 1) App screens page
  const appPage = getOrCreatePage(APP_PAGE_NAME);
  figma.currentPage = appPage;

  // Clear old frames for main screens
  for (const node of [...appPage.children]) {
    if (
      node.type === "FRAME" &&
      (node.name === "Home" ||
        node.name === "AI Chat" ||
        node.name === "Meal Planner" ||
        node.name === "Bedtime Routine" ||
        node.name === "Weekly Chore Chart")
    ) {
      node.remove();
    }
  }

  buildHomeScreen(appPage, accentColor);
  buildChatScreen(appPage, accentColor);
  buildMealPlannerScreen(appPage, accentColor);
  buildRoutineScreen(appPage, accentColor);
  buildChoresScreen(appPage, accentColor);

  // 2) Design System page
  buildDesignSystemPage(accentColor);

  figma.notify("Parenting Assistant UI + Design System generated ✅");
  figma.closePlugin();
}

if (figma.command === "generate-ui" || figma.command === "") {
  run();
} else {
  run();
}
