// Zia Design System Generator
// Plain JS Figma plugin – no bundler needed.
// When run, it creates or updates:
//
// 1) A page "Zia UI (Generated)" with 6 core screens:
//    - Home (with proactive suggestions)
//    - AI Chat
//    - Meal Planner
//    - Bedtime Routine (with timeline visualization)
//    - Weekly Chore Chart
//    - Saved Items
//
// 2) A page "Zia – Design System" with components:
//    - Buttons (primary / secondary / ghost)
//    - Cards (meal card, routine card, chore card)
//    - Chat bubbles (user / assistant)
//    - State components (empty, error, success, loading)
//    - Preset chips (selected / unselected)
//    - Feature headers
//    - Timeline components (duration badge, timeline view with steps)
//    - Suggestion components (suggestion card, suggestion pill)
//
// 3) Updated Home screen with Quick Actions section

const APP_PAGE_NAME = "Zia UI (Generated)";
const DS_PAGE_NAME = "Zia – Design System";

// ------------------------------
// Design Tokens (synced with iOS DesignSystem.swift)
// ------------------------------

const DS = {
  Colors: {
    // Core backgrounds
    bgPrimary: { r: 1, g: 1, b: 1 },                      // #FFFFFF
    bgSurface: { r: 0.969, g: 0.969, b: 0.980 },          // #F7F7FA

    // Primary UI color - Charcoal (neutral, not feature-specific)
    primary: { r: 0.216, g: 0.255, b: 0.318 },            // #374151
    primarySoft: { r: 0.953, g: 0.957, b: 0.965 },        // #F3F4F6

    // Feature-specific colors
    featureMeals: { r: 0.063, g: 0.725, b: 0.506 },       // #10B981 (green)
    featureRoutines: { r: 0.545, g: 0.361, b: 0.965 },    // #8B5CF6 (purple)
    featureChores: { r: 0.231, g: 0.510, b: 0.965 },      // #3B82F6 (blue)

    // Feature soft backgrounds
    featureMealsSoft: { r: 0.820, g: 0.980, b: 0.898 },   // #D1FAE5
    featureRoutinesSoft: { r: 0.929, g: 0.914, b: 0.996 },// #EDE9FE
    featureChoresSoft: { r: 0.859, g: 0.914, b: 0.996 },  // #DBEAFE

    // Status colors
    danger: { r: 0.863, g: 0.149, b: 0.149 },             // #DC2626
    success: { r: 0.133, g: 0.773, b: 0.369 },            // #22C55E

    // Text colors
    textPrimary: { r: 0.067, g: 0.094, b: 0.153 },        // #111827
    textSecondary: { r: 0.420, g: 0.447, b: 0.502 },      // #6B7280
    textTertiary: { r: 0.612, g: 0.639, b: 0.686 },       // #9CA3AF

    // Chat bubbles - neutral
    userBubble: { r: 0.216, g: 0.255, b: 0.318 },         // #374151
    assistantBubble: { r: 0.953, g: 0.957, b: 0.965 },    // #F3F4F6

    // Borders and dividers
    border: { r: 0.898, g: 0.906, b: 0.922 },             // #E5E7EB
    divider: { r: 0.953, g: 0.957, b: 0.965 },            // #F3F4F6
    surfaceElevated: { r: 0.976, g: 0.980, b: 0.984 },    // #F9FAFB

    // Legacy aliases (for backwards compatibility)
    accent: { r: 0.231, g: 0.510, b: 0.965 },             // #3B82F6 (featureChores)
    accentSoft: { r: 0.859, g: 0.914, b: 0.996 },         // #DBEAFE
    badgeFresh: { r: 0.063, g: 0.725, b: 0.506 },         // #10B981 (featureMeals)
    badgeSleep: { r: 0.545, g: 0.361, b: 0.965 },         // #8B5CF6 (featureRoutines)
  },
  Spacing: {
    xxs: 2,
    xs: 4,
    sm: 8,
    md: 12,
    lg: 16,
    xl: 24,
    xxl: 32,
  },
  Radius: {
    sm: 8,
    md: 12,
    lg: 16,
    pill: 999,
  },
  Typography: {
    title: { size: 24, weight: "Bold" },
    subtitle: { size: 18, weight: "Medium" },
    titleMedium: { size: 20, weight: "Medium" },
    titleSmall: { size: 18, weight: "Medium" },
    body: { size: 15, weight: "Regular" },
    bodyMedium: { size: 15, weight: "Regular" },
    bodySmall: { size: 13, weight: "Regular" },
    caption: { size: 13, weight: "Regular" },
    labelLarge: { size: 15, weight: "Medium" },
    labelMedium: { size: 13, weight: "Medium" },
    labelSmall: { size: 11, weight: "Medium" },
  }
};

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
  frame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  frame.cornerRadius = 40;
  frame.clipsContent = true;

  // Auto layout column
  frame.layoutMode = "VERTICAL";
  frame.primaryAxisSizingMode = "FIXED";
  frame.counterAxisSizingMode = "FIXED";
  frame.primaryAxisAlignItems = "MIN";
  frame.counterAxisAlignItems = "CENTER";
  frame.paddingTop = DS.Spacing.xl;
  frame.paddingBottom = DS.Spacing.xl;
  frame.paddingLeft = DS.Spacing.lg;
  frame.paddingRight = DS.Spacing.lg;
  frame.itemSpacing = DS.Spacing.lg;

  return frame;
}

function createTitle(frame, text) {
  const title = figma.createText();
  title.name = "Title";
  title.characters = text;
  title.fontSize = DS.Typography.title.size;
  title.fontName = { family: "Inter", style: DS.Typography.title.weight };
  title.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  frame.appendChild(title);
}

function createSubTitle(frame, text) {
  const sub = figma.createText();
  sub.name = "Subtitle";
  sub.characters = text;
  sub.fontSize = DS.Typography.body.size;
  sub.fontName = { family: "Inter", style: DS.Typography.body.weight };
  sub.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  frame.appendChild(sub);
}

// ------------------------------
// Helpers: button / card primitives
// ------------------------------

function createButtonNode(label, variant = "primary", customColor = null) {
  const accentColor = customColor || DS.Colors.accent;
  const button = figma.createFrame();
  button.name = `Button / ${variant}`;

  button.layoutMode = "HORIZONTAL";
  button.primaryAxisSizingMode = "AUTO";
  button.counterAxisSizingMode = "AUTO";
  button.primaryAxisAlignItems = "CENTER";
  button.counterAxisAlignItems = "CENTER";
  button.paddingLeft = DS.Spacing.lg;
  button.paddingRight = DS.Spacing.lg;
  button.paddingTop = DS.Spacing.sm;
  button.paddingBottom = DS.Spacing.sm;
  button.itemSpacing = DS.Spacing.xs;
  button.cornerRadius = DS.Radius.md;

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
    button.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];
    button.strokes = [{ type: "SOLID", color: accentColor }];
    button.strokeWeight = 1.5;
  } else {
    button.fills = []; // ghost
  }

  const labelNode = figma.createText();
  labelNode.characters = label;
  labelNode.fontSize = DS.Typography.labelLarge.size;
  labelNode.fontName = { family: "Inter", style: DS.Typography.labelLarge.weight };
  labelNode.fills = [
    {
      type: "SOLID",
      color: variant === "primary" ? DS.Colors.bgPrimary : accentColor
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
  card.paddingLeft = DS.Spacing.md;
  card.paddingRight = DS.Spacing.md;
  card.paddingTop = DS.Spacing.md;
  card.paddingBottom = DS.Spacing.md;
  card.itemSpacing = DS.Spacing.sm;
  card.cornerRadius = DS.Radius.lg;
  card.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];
  card.effects = [
    {
      type: "DROP_SHADOW",
      color: { r: 0, g: 0, b: 0, a: 0.05 },
      offset: { x: 0, y: 2 },
      radius: 8,
      spread: 0,
      visible: true,
      blendMode: "NORMAL"
    }
  ];

  const title = figma.createText();
  title.characters = titleText;
  title.fontSize = DS.Typography.titleSmall.size;
  title.fontName = { family: "Inter", style: DS.Typography.titleSmall.weight };
  title.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];

  const body = figma.createText();
  body.characters = bodyText;
  body.fontSize = DS.Typography.bodyMedium.size;
  body.fontName = { family: "Inter", style: DS.Typography.bodyMedium.weight };
  body.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];

  card.appendChild(title);
  card.appendChild(body);
  return card;
}

// ------------------------------
// Helpers: chat bubbles
// ------------------------------

function createChatBubbleNode(text, sender) {
  const frame = figma.createFrame();
  frame.name = `Bubble / ${sender === "user" ? "User" : "Assistant"}`;
  frame.layoutMode = "VERTICAL";
  frame.primaryAxisSizingMode = "AUTO";
  frame.counterAxisSizingMode = "AUTO";
  frame.paddingLeft = DS.Spacing.md;
  frame.paddingRight = DS.Spacing.md;
  frame.paddingTop = DS.Spacing.sm;
  frame.paddingBottom = DS.Spacing.sm;
  frame.cornerRadius = DS.Radius.md;

  if (sender === "user") {
    frame.fills = [{ type: "SOLID", color: DS.Colors.accent }];
  } else {
    frame.fills = [{ type: "SOLID", color: DS.Colors.accentSoft }];
  }

  const t = figma.createText();
  t.characters = text;
  t.fontSize = DS.Typography.bodyMedium.size;
  t.fontName = { family: "Inter", style: sender === "user" ? "Medium" : "Regular" };
  t.fills = [
    {
      type: "SOLID",
      color: sender === "user" ? DS.Colors.bgPrimary : DS.Colors.textPrimary
    }
  ];

  frame.appendChild(t);
  return frame;
}

// ------------------------------
// NEW: State Components
// ------------------------------

function createErrorBannerNode(message, showRetry = true) {
  const banner = figma.createFrame();
  banner.name = "DSErrorBannerView";
  banner.layoutMode = "HORIZONTAL";
  banner.primaryAxisSizingMode = "AUTO";
  banner.counterAxisSizingMode = "AUTO";
  banner.primaryAxisAlignItems = "CENTER";
  banner.counterAxisAlignItems = "CENTER";
  banner.paddingLeft = DS.Spacing.md;
  banner.paddingRight = DS.Spacing.md;
  banner.paddingTop = DS.Spacing.md;
  banner.paddingBottom = DS.Spacing.md;
  banner.itemSpacing = DS.Spacing.sm;
  banner.cornerRadius = DS.Radius.md;
  banner.fills = [{ type: "SOLID", color: DS.Colors.danger, opacity: 0.1 }];

  // Warning icon (triangle)
  const icon = figma.createText();
  icon.characters = "⚠";
  icon.fontSize = 18;
  icon.fontName = { family: "Inter", style: "Regular" };
  icon.fills = [{ type: "SOLID", color: DS.Colors.danger }];
  banner.appendChild(icon);

  // Message
  const msg = figma.createText();
  msg.characters = message;
  msg.fontSize = DS.Typography.bodyMedium.size;
  msg.fontName = { family: "Inter", style: DS.Typography.bodyMedium.weight };
  msg.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  banner.appendChild(msg);

  // Retry button
  if (showRetry) {
    const retry = figma.createText();
    retry.characters = "Retry";
    retry.fontSize = DS.Typography.labelMedium.size;
    retry.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
    retry.fills = [{ type: "SOLID", color: DS.Colors.accent }];
    banner.appendChild(retry);
  }

  return banner;
}

function createSuccessBannerNode(message) {
  const banner = figma.createFrame();
  banner.name = "DSSuccessBannerView";
  banner.layoutMode = "HORIZONTAL";
  banner.primaryAxisSizingMode = "AUTO";
  banner.counterAxisSizingMode = "AUTO";
  banner.primaryAxisAlignItems = "CENTER";
  banner.counterAxisAlignItems = "CENTER";
  banner.paddingLeft = DS.Spacing.md;
  banner.paddingRight = DS.Spacing.md;
  banner.paddingTop = DS.Spacing.md;
  banner.paddingBottom = DS.Spacing.md;
  banner.itemSpacing = DS.Spacing.sm;
  banner.cornerRadius = DS.Radius.md;
  banner.fills = [{ type: "SOLID", color: DS.Colors.badgeFresh, opacity: 0.1 }];

  // Checkmark icon
  const icon = figma.createText();
  icon.characters = "✓";
  icon.fontSize = 18;
  icon.fontName = { family: "Inter", style: "Bold" };
  icon.fills = [{ type: "SOLID", color: DS.Colors.badgeFresh }];
  banner.appendChild(icon);

  // Message
  const msg = figma.createText();
  msg.characters = message;
  msg.fontSize = DS.Typography.bodyMedium.size;
  msg.fontName = { family: "Inter", style: DS.Typography.bodyMedium.weight };
  msg.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  banner.appendChild(msg);

  return banner;
}

function createLoadingCardNode(message) {
  const card = figma.createFrame();
  card.name = "DSLoadingCardView";
  card.layoutMode = "HORIZONTAL";
  card.primaryAxisSizingMode = "AUTO";
  card.counterAxisSizingMode = "AUTO";
  card.primaryAxisAlignItems = "CENTER";
  card.counterAxisAlignItems = "CENTER";
  card.paddingLeft = DS.Spacing.md;
  card.paddingRight = DS.Spacing.md;
  card.paddingTop = DS.Spacing.md;
  card.paddingBottom = DS.Spacing.md;
  card.itemSpacing = DS.Spacing.md;
  card.cornerRadius = DS.Radius.md;
  card.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];

  // Spinner placeholder (circle)
  const spinner = figma.createEllipse();
  spinner.name = "Spinner";
  spinner.resize(20, 20);
  spinner.fills = [];
  spinner.strokes = [{ type: "SOLID", color: DS.Colors.accent }];
  spinner.strokeWeight = 2;
  card.appendChild(spinner);

  // Message
  const msg = figma.createText();
  msg.characters = message;
  msg.fontSize = DS.Typography.bodyMedium.size;
  msg.fontName = { family: "Inter", style: "Regular" };
  msg.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  msg.fontName = { family: "Inter", style: "Regular" };
  card.appendChild(msg);

  return card;
}

function createEmptyStateNode(icon, title, message, actionTitle = null) {
  const container = figma.createFrame();
  container.name = "DSEmptyStateView";
  container.layoutMode = "VERTICAL";
  container.primaryAxisSizingMode = "AUTO";
  container.counterAxisSizingMode = "AUTO";
  container.primaryAxisAlignItems = "CENTER";
  container.counterAxisAlignItems = "CENTER";
  container.itemSpacing = DS.Spacing.lg;
  container.paddingTop = DS.Spacing.xxl;
  container.paddingBottom = DS.Spacing.xxl;
  container.paddingLeft = DS.Spacing.xl;
  container.paddingRight = DS.Spacing.xl;
  container.fills = [];

  // Icon circle
  const iconCircle = figma.createEllipse();
  iconCircle.name = "Icon Background";
  iconCircle.resize(100, 100);
  iconCircle.fills = [{ type: "SOLID", color: DS.Colors.textTertiary, opacity: 0.1 }];
  container.appendChild(iconCircle);

  // Icon text placeholder
  const iconText = figma.createText();
  iconText.characters = icon;
  iconText.fontSize = 44;
  iconText.fontName = { family: "Inter", style: "Regular" };
  iconText.fills = [{ type: "SOLID", color: DS.Colors.textTertiary }];
  container.appendChild(iconText);

  // Title
  const titleNode = figma.createText();
  titleNode.characters = title;
  titleNode.fontSize = DS.Typography.titleMedium.size;
  titleNode.fontName = { family: "Inter", style: DS.Typography.titleMedium.weight };
  titleNode.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  titleNode.textAlignHorizontal = "CENTER";
  container.appendChild(titleNode);

  // Message
  const msgNode = figma.createText();
  msgNode.characters = message;
  msgNode.fontSize = DS.Typography.body.size;
  msgNode.fontName = { family: "Inter", style: DS.Typography.body.weight };
  msgNode.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  msgNode.textAlignHorizontal = "CENTER";
  container.appendChild(msgNode);

  // Action button
  if (actionTitle) {
    const btn = createButtonNode(actionTitle, "primary");
    container.appendChild(btn);
  }

  return container;
}

// ------------------------------
// NEW: Preset Chips
// ------------------------------

function createPresetChipNode(label, isSelected = false) {
  const chip = figma.createFrame();
  chip.name = `PresetChip / ${isSelected ? "Selected" : "Unselected"}`;
  chip.layoutMode = "HORIZONTAL";
  chip.primaryAxisSizingMode = "AUTO";
  chip.counterAxisSizingMode = "AUTO";
  chip.primaryAxisAlignItems = "CENTER";
  chip.counterAxisAlignItems = "CENTER";
  chip.paddingLeft = DS.Spacing.md;
  chip.paddingRight = DS.Spacing.md;
  chip.paddingTop = DS.Spacing.sm;
  chip.paddingBottom = DS.Spacing.sm;
  chip.cornerRadius = DS.Radius.pill;

  if (isSelected) {
    chip.fills = [{ type: "SOLID", color: DS.Colors.accent }];
  } else {
    chip.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];
    chip.strokes = [{ type: "SOLID", color: DS.Colors.border }];
    chip.strokeWeight = 1;
  }

  const labelNode = figma.createText();
  labelNode.characters = label;
  labelNode.fontSize = DS.Typography.labelMedium.size;
  labelNode.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
  labelNode.fills = [
    {
      type: "SOLID",
      color: isSelected ? DS.Colors.bgPrimary : DS.Colors.textPrimary
    }
  ];

  chip.appendChild(labelNode);
  return chip;
}

function createPresetChipGroupNode(label, options, selectedIndex = 0) {
  const group = figma.createFrame();
  group.name = `PresetChipGroup / ${label}`;
  group.layoutMode = "VERTICAL";
  group.primaryAxisSizingMode = "AUTO";
  group.counterAxisSizingMode = "AUTO";
  group.itemSpacing = DS.Spacing.sm;
  group.fills = [];

  // Label
  const labelNode = figma.createText();
  labelNode.characters = label;
  labelNode.fontSize = DS.Typography.labelMedium.size;
  labelNode.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
  labelNode.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  group.appendChild(labelNode);

  // Chips row
  const chipsRow = figma.createFrame();
  chipsRow.name = "Chips";
  chipsRow.layoutMode = "HORIZONTAL";
  chipsRow.primaryAxisSizingMode = "AUTO";
  chipsRow.counterAxisSizingMode = "AUTO";
  chipsRow.itemSpacing = DS.Spacing.sm;
  chipsRow.fills = [];

  options.forEach((opt, i) => {
    const chip = createPresetChipNode(opt, i === selectedIndex);
    chipsRow.appendChild(chip);
  });

  group.appendChild(chipsRow);
  return group;
}

// ------------------------------
// NEW: Feature Header
// ------------------------------

function createFeatureHeaderNode(icon, iconColorName, title, subtitle) {
  const iconColor = DS.Colors[iconColorName] || DS.Colors.accent;

  const header = figma.createFrame();
  header.name = "FeatureHeaderView";
  header.layoutMode = "VERTICAL";
  header.primaryAxisSizingMode = "AUTO";
  header.counterAxisSizingMode = "AUTO";
  header.itemSpacing = DS.Spacing.md;
  header.paddingTop = DS.Spacing.lg;
  header.fills = [];

  // Icon circle
  const iconContainer = figma.createFrame();
  iconContainer.name = "Icon Container";
  iconContainer.resize(56, 56);
  iconContainer.cornerRadius = 28;
  iconContainer.fills = [{ type: "SOLID", color: iconColor, opacity: 0.15 }];
  iconContainer.layoutMode = "HORIZONTAL";
  iconContainer.primaryAxisAlignItems = "CENTER";
  iconContainer.counterAxisAlignItems = "CENTER";

  const iconText = figma.createText();
  iconText.characters = icon;
  iconText.fontSize = 24;
  iconText.fontName = { family: "Inter", style: "Regular" };
  iconText.fills = [{ type: "SOLID", color: iconColor }];
  iconContainer.appendChild(iconText);
  header.appendChild(iconContainer);

  // Title
  const titleNode = figma.createText();
  titleNode.characters = title;
  titleNode.fontSize = DS.Typography.title.size;
  titleNode.fontName = { family: "Inter", style: DS.Typography.title.weight };
  titleNode.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  header.appendChild(titleNode);

  // Subtitle
  const subtitleNode = figma.createText();
  subtitleNode.characters = subtitle;
  subtitleNode.fontSize = DS.Typography.body.size;
  subtitleNode.fontName = { family: "Inter", style: DS.Typography.body.weight };
  subtitleNode.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  header.appendChild(subtitleNode);

  return header;
}

// ------------------------------
// NEW: Timeline Components
// ------------------------------

function createDurationBadgeNode(duration, isApproximate = false, colorName = "badgeSleep") {
  const color = DS.Colors[colorName] || DS.Colors.badgeSleep;

  const badge = figma.createFrame();
  badge.name = "DurationBadgeView";
  badge.layoutMode = "HORIZONTAL";
  badge.primaryAxisSizingMode = "AUTO";
  badge.counterAxisSizingMode = "AUTO";
  badge.primaryAxisAlignItems = "CENTER";
  badge.counterAxisAlignItems = "CENTER";
  badge.paddingLeft = DS.Spacing.md;
  badge.paddingRight = DS.Spacing.md;
  badge.paddingTop = DS.Spacing.sm;
  badge.paddingBottom = DS.Spacing.sm;
  badge.itemSpacing = DS.Spacing.sm;
  badge.cornerRadius = DS.Radius.pill;
  badge.fills = [{ type: "SOLID", color: color, opacity: 0.1 }];

  // Clock icon
  const icon = figma.createText();
  icon.characters = "🕐";
  icon.fontSize = 16;
  icon.fontName = { family: "Inter", style: "Regular" };
  badge.appendChild(icon);

  // Duration text
  const text = figma.createText();
  text.characters = isApproximate ? `~${duration} min` : `${duration} min total`;
  text.fontSize = DS.Typography.labelLarge.size;
  text.fontName = { family: "Inter", style: DS.Typography.labelLarge.weight };
  text.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  badge.appendChild(text);

  return badge;
}

function createTimelineStepCardNode(timeLabel, title, description, colorName = "badgeSleep") {
  const color = DS.Colors[colorName] || DS.Colors.badgeSleep;

  const card = figma.createFrame();
  card.name = "TimelineStepCard";
  card.layoutMode = "VERTICAL";
  card.primaryAxisSizingMode = "AUTO";
  card.counterAxisSizingMode = "AUTO";
  card.primaryAxisAlignItems = "MIN";
  card.counterAxisAlignItems = "MIN";
  card.paddingLeft = DS.Spacing.md;
  card.paddingRight = DS.Spacing.md;
  card.paddingTop = DS.Spacing.md;
  card.paddingBottom = DS.Spacing.md;
  card.itemSpacing = DS.Spacing.sm;
  card.cornerRadius = DS.Radius.md;
  card.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];
  card.effects = [
    {
      type: "DROP_SHADOW",
      color: { r: 0, g: 0, b: 0, a: 0.03 },
      offset: { x: 0, y: 2 },
      radius: 4,
      spread: 0,
      visible: true,
      blendMode: "NORMAL"
    }
  ];

  // Time label badge
  const timeBadge = figma.createFrame();
  timeBadge.name = "Time Badge";
  timeBadge.layoutMode = "HORIZONTAL";
  timeBadge.primaryAxisSizingMode = "AUTO";
  timeBadge.counterAxisSizingMode = "AUTO";
  timeBadge.paddingLeft = DS.Spacing.sm;
  timeBadge.paddingRight = DS.Spacing.sm;
  timeBadge.paddingTop = DS.Spacing.xxs;
  timeBadge.paddingBottom = DS.Spacing.xxs;
  timeBadge.cornerRadius = DS.Radius.sm;
  timeBadge.fills = [{ type: "SOLID", color: color, opacity: 0.1 }];

  const timeText = figma.createText();
  timeText.characters = timeLabel;
  timeText.fontSize = DS.Typography.labelMedium.size;
  timeText.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
  timeText.fills = [{ type: "SOLID", color: color }];
  timeBadge.appendChild(timeText);
  card.appendChild(timeBadge);

  // Title
  const titleNode = figma.createText();
  titleNode.characters = title;
  titleNode.fontSize = DS.Typography.titleSmall.size;
  titleNode.fontName = { family: "Inter", style: DS.Typography.titleSmall.weight };
  titleNode.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  card.appendChild(titleNode);

  // Description
  const descNode = figma.createText();
  descNode.characters = description;
  descNode.fontSize = DS.Typography.bodyMedium.size;
  descNode.fontName = { family: "Inter", style: DS.Typography.bodyMedium.weight };
  descNode.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  card.appendChild(descNode);

  return card;
}

function createTimelineRowNode(timeLabel, title, description, isFirst, isLast, colorName = "badgeSleep") {
  const color = DS.Colors[colorName] || DS.Colors.badgeSleep;

  const row = figma.createFrame();
  row.name = "TimelineRow";
  row.layoutMode = "HORIZONTAL";
  row.primaryAxisSizingMode = "AUTO";
  row.counterAxisSizingMode = "AUTO";
  row.primaryAxisAlignItems = "MIN";
  row.counterAxisAlignItems = "MIN";
  row.itemSpacing = DS.Spacing.md;
  row.fills = [];

  // Timeline column (line + node)
  const timelineCol = figma.createFrame();
  timelineCol.name = "Timeline Column";
  timelineCol.layoutMode = "VERTICAL";
  timelineCol.primaryAxisSizingMode = "AUTO";
  timelineCol.counterAxisSizingMode = "FIXED";
  timelineCol.resize(32, 80);
  timelineCol.primaryAxisAlignItems = "CENTER";
  timelineCol.counterAxisAlignItems = "CENTER";
  timelineCol.fills = [];

  // Top line segment (hidden for first)
  if (!isFirst) {
    const topLine = figma.createRectangle();
    topLine.name = "Top Line";
    topLine.resize(2, DS.Spacing.sm);
    topLine.fills = [{ type: "SOLID", color: color }];
    timelineCol.appendChild(topLine);
  }

  // Node circle
  const nodeOuter = figma.createEllipse();
  nodeOuter.name = "Node Outer";
  nodeOuter.resize(16, 16);
  nodeOuter.fills = [{ type: "SOLID", color: color, opacity: 0.2 }];
  timelineCol.appendChild(nodeOuter);

  const nodeInner = figma.createEllipse();
  nodeInner.name = "Node Inner";
  nodeInner.resize(8, 8);
  nodeInner.fills = [{ type: "SOLID", color: color }];
  timelineCol.appendChild(nodeInner);

  // Bottom line segment (hidden for last)
  if (!isLast) {
    const bottomLine = figma.createRectangle();
    bottomLine.name = "Bottom Line";
    bottomLine.resize(2, 40);
    bottomLine.fills = [{ type: "SOLID", color: color }];
    timelineCol.appendChild(bottomLine);
  }

  row.appendChild(timelineCol);

  // Step card
  const stepCard = createTimelineStepCardNode(timeLabel, title, description, colorName);
  row.appendChild(stepCard);

  return row;
}

function createRoutineTimelineNode(steps, colorName = "badgeSleep") {
  const timeline = figma.createFrame();
  timeline.name = "RoutineTimelineView";
  timeline.layoutMode = "VERTICAL";
  timeline.primaryAxisSizingMode = "AUTO";
  timeline.counterAxisSizingMode = "AUTO";
  timeline.itemSpacing = 0;
  timeline.fills = [];

  steps.forEach((step, index) => {
    const isFirst = index === 0;
    const isLast = index === steps.length - 1;
    const row = createTimelineRowNode(
      step.timeLabel,
      step.title,
      step.description,
      isFirst,
      isLast,
      colorName
    );
    timeline.appendChild(row);
  });

  return timeline;
}

// ------------------------------
// NEW: Suggestion Components (Step 45)
// ------------------------------

function createSuggestionCardNode(title, description, icon, colorHex, actionLabel) {
  // Convert hex to RGB
  const hexToRgb = (hex) => {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return result ? {
      r: parseInt(result[1], 16) / 255,
      g: parseInt(result[2], 16) / 255,
      b: parseInt(result[3], 16) / 255
    } : DS.Colors.accent;
  };

  const color = hexToRgb(colorHex);

  const card = figma.createFrame();
  card.name = "DSSuggestionCard";
  card.layoutMode = "HORIZONTAL";
  card.primaryAxisSizingMode = "AUTO";
  card.counterAxisSizingMode = "AUTO";
  card.primaryAxisAlignItems = "CENTER";
  card.counterAxisAlignItems = "CENTER";
  card.paddingLeft = DS.Spacing.md;
  card.paddingRight = DS.Spacing.md;
  card.paddingTop = DS.Spacing.md;
  card.paddingBottom = DS.Spacing.md;
  card.itemSpacing = DS.Spacing.md;
  card.cornerRadius = DS.Radius.md;
  card.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];
  card.effects = [
    {
      type: "DROP_SHADOW",
      color: { r: 0, g: 0, b: 0, a: 0.05 },
      offset: { x: 0, y: 2 },
      radius: 8,
      spread: 0,
      visible: true,
      blendMode: "NORMAL"
    }
  ];

  // Icon circle
  const iconContainer = figma.createFrame();
  iconContainer.name = "Icon Container";
  iconContainer.resize(48, 48);
  iconContainer.cornerRadius = 24;
  iconContainer.fills = [{ type: "SOLID", color: color, opacity: 0.15 }];
  iconContainer.layoutMode = "HORIZONTAL";
  iconContainer.primaryAxisAlignItems = "CENTER";
  iconContainer.counterAxisAlignItems = "CENTER";

  const iconText = figma.createText();
  iconText.characters = icon;
  iconText.fontSize = 22;
  iconText.fontName = { family: "Inter", style: "Regular" };
  iconText.fills = [{ type: "SOLID", color: color }];
  iconContainer.appendChild(iconText);
  card.appendChild(iconContainer);

  // Content column
  const content = figma.createFrame();
  content.name = "Content";
  content.layoutMode = "VERTICAL";
  content.primaryAxisSizingMode = "AUTO";
  content.counterAxisSizingMode = "AUTO";
  content.itemSpacing = DS.Spacing.xxs;
  content.fills = [];
  content.layoutGrow = 1;

  const titleNode = figma.createText();
  titleNode.characters = title;
  titleNode.fontSize = DS.Typography.labelLarge.size;
  titleNode.fontName = { family: "Inter", style: DS.Typography.labelLarge.weight };
  titleNode.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  content.appendChild(titleNode);

  const descNode = figma.createText();
  descNode.characters = description;
  descNode.fontSize = DS.Typography.bodySmall.size;
  descNode.fontName = { family: "Inter", style: DS.Typography.bodySmall.weight };
  descNode.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  content.appendChild(descNode);

  card.appendChild(content);

  // Action button
  const actionBtn = figma.createFrame();
  actionBtn.name = "Action Button";
  actionBtn.layoutMode = "HORIZONTAL";
  actionBtn.primaryAxisSizingMode = "AUTO";
  actionBtn.counterAxisSizingMode = "AUTO";
  actionBtn.paddingLeft = DS.Spacing.sm;
  actionBtn.paddingRight = DS.Spacing.sm;
  actionBtn.paddingTop = DS.Spacing.xs;
  actionBtn.paddingBottom = DS.Spacing.xs;
  actionBtn.cornerRadius = DS.Radius.pill;
  actionBtn.fills = [{ type: "SOLID", color: color }];

  const actionText = figma.createText();
  actionText.characters = actionLabel;
  actionText.fontSize = DS.Typography.labelSmall.size;
  actionText.fontName = { family: "Inter", style: DS.Typography.labelSmall.weight };
  actionText.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];
  actionBtn.appendChild(actionText);

  card.appendChild(actionBtn);

  return card;
}

function createSuggestionPillNode(title, icon, colorHex) {
  // Convert hex to RGB
  const hexToRgb = (hex) => {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return result ? {
      r: parseInt(result[1], 16) / 255,
      g: parseInt(result[2], 16) / 255,
      b: parseInt(result[3], 16) / 255
    } : DS.Colors.accent;
  };

  const color = hexToRgb(colorHex);

  const pill = figma.createFrame();
  pill.name = "DSSuggestionPill";
  pill.layoutMode = "HORIZONTAL";
  pill.primaryAxisSizingMode = "AUTO";
  pill.counterAxisSizingMode = "AUTO";
  pill.primaryAxisAlignItems = "CENTER";
  pill.counterAxisAlignItems = "CENTER";
  pill.paddingLeft = DS.Spacing.sm;
  pill.paddingRight = DS.Spacing.sm;
  pill.paddingTop = DS.Spacing.xs;
  pill.paddingBottom = DS.Spacing.xs;
  pill.itemSpacing = DS.Spacing.xs;
  pill.cornerRadius = DS.Radius.pill;
  pill.fills = [{ type: "SOLID", color: color, opacity: 0.1 }];
  pill.strokes = [{ type: "SOLID", color: color, opacity: 0.3 }];
  pill.strokeWeight = 1;

  // Icon
  const iconText = figma.createText();
  iconText.characters = icon;
  iconText.fontSize = 14;
  iconText.fontName = { family: "Inter", style: "Regular" };
  iconText.fills = [{ type: "SOLID", color: color }];
  pill.appendChild(iconText);

  // Title
  const titleNode = figma.createText();
  titleNode.characters = title;
  titleNode.fontSize = DS.Typography.labelSmall.size;
  titleNode.fontName = { family: "Inter", style: DS.Typography.labelSmall.weight };
  titleNode.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  pill.appendChild(titleNode);

  return pill;
}

// ------------------------------
// App screens (wireframes)
// ------------------------------

function buildHomeScreen(page) {
  const frame = createFrameBase("Home", 0, 0);

  createTitle(frame, "Good morning");
  createSubTitle(frame, "Here's what's happening today");

  // For You section (Step 45: Proactive Suggestions)
  const forYouSection = figma.createFrame();
  forYouSection.name = "For You Section";
  forYouSection.layoutMode = "VERTICAL";
  forYouSection.primaryAxisSizingMode = "AUTO";
  forYouSection.counterAxisSizingMode = "FIXED";
  forYouSection.resize(358, 100);
  forYouSection.itemSpacing = DS.Spacing.sm;
  forYouSection.fills = [];

  const forYouLabel = figma.createText();
  forYouLabel.characters = "For You";
  forYouLabel.fontSize = DS.Typography.subtitle.size;
  forYouLabel.fontName = { family: "Inter", style: DS.Typography.subtitle.weight };
  forYouLabel.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  forYouSection.appendChild(forYouLabel);

  // Add suggestion cards
  forYouSection.appendChild(createSuggestionCardNode(
    "Plan this week's meals",
    "Sunday is a great day to prep for the week",
    "🍽️",
    "#22C55E",
    "Plan"
  ));

  forYouSection.appendChild(createSuggestionCardNode(
    "Bedtime routine reminder",
    "It's almost 7 PM - time to wind down",
    "🌙",
    "#8B5CF6",
    "Start"
  ));

  frame.appendChild(forYouSection);

  // Today section with summary rows
  const todaySection = figma.createFrame();
  todaySection.name = "Today Section";
  todaySection.layoutMode = "VERTICAL";
  todaySection.primaryAxisSizingMode = "AUTO";
  todaySection.counterAxisSizingMode = "FIXED";
  todaySection.resize(358, 100);
  todaySection.itemSpacing = DS.Spacing.sm;
  todaySection.fills = [];

  const sectionLabel = figma.createText();
  sectionLabel.characters = "Today";
  sectionLabel.fontSize = DS.Typography.subtitle.size;
  sectionLabel.fontName = { family: "Inter", style: DS.Typography.subtitle.weight };
  sectionLabel.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  todaySection.appendChild(sectionLabel);

  todaySection.appendChild(createCardNode("Dinner: Chicken Tacos", "Prep time ~30 min", "meal"));
  todaySection.appendChild(createCardNode("Bedtime at 7:30 PM", "4 steps · 45 min routine", "routine"));
  todaySection.appendChild(createCardNode("3 chores today", "Kitchen, vacuum, trash", "chore"));

  frame.appendChild(todaySection);

  // Quick Access
  const quickAccess = figma.createFrame();
  quickAccess.name = "Quick Access";
  quickAccess.layoutMode = "HORIZONTAL";
  quickAccess.primaryAxisSizingMode = "AUTO";
  quickAccess.counterAxisSizingMode = "AUTO";
  quickAccess.itemSpacing = DS.Spacing.md;
  quickAccess.fills = [];

  quickAccess.appendChild(createButtonNode("Pantry", "secondary"));
  quickAccess.appendChild(createButtonNode("Saved", "secondary"));

  frame.appendChild(quickAccess);

  page.appendChild(frame);
}

function buildChatScreen(page) {
  const frame = createFrameBase("AI Chat", 420, 0);

  createTitle(frame, "Chat");

  // Quick action chips
  const chipsRow = figma.createFrame();
  chipsRow.name = "Quick Actions";
  chipsRow.layoutMode = "HORIZONTAL";
  chipsRow.primaryAxisSizingMode = "AUTO";
  chipsRow.counterAxisSizingMode = "AUTO";
  chipsRow.itemSpacing = DS.Spacing.sm;
  chipsRow.fills = [];

  chipsRow.appendChild(createPresetChipNode("Plan dinners", false));
  chipsRow.appendChild(createPresetChipNode("Bedtime help", false));
  chipsRow.appendChild(createPresetChipNode("Chore chart", false));

  frame.appendChild(chipsRow);

  // Chat bubbles
  frame.appendChild(createChatBubbleNode("Plan 5 easy dinners for this week", "user"));
  frame.appendChild(createChatBubbleNode("I'll create a meal plan with kid-friendly recipes and a grocery list.", "assistant"));

  // Thinking indicator
  frame.appendChild(createLoadingCardNode("Thinking..."));

  page.appendChild(frame);
}

function buildMealPlannerScreen(page) {
  const frame = createFrameBase("Meal Planner", 840, 0);

  // Feature header
  const header = createFeatureHeaderNode("🍴", "badgeFresh", "Meal Planner", "Plan delicious kid-friendly meals");
  frame.appendChild(header);

  // Preset section
  const presetSection = figma.createFrame();
  presetSection.name = "Preset Section";
  presetSection.layoutMode = "VERTICAL";
  presetSection.primaryAxisSizingMode = "AUTO";
  presetSection.counterAxisSizingMode = "AUTO";
  presetSection.itemSpacing = DS.Spacing.lg;
  presetSection.paddingLeft = DS.Spacing.md;
  presetSection.paddingRight = DS.Spacing.md;
  presetSection.paddingTop = DS.Spacing.md;
  presetSection.paddingBottom = DS.Spacing.md;
  presetSection.cornerRadius = DS.Radius.md;
  presetSection.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];

  const presetTitle = figma.createText();
  presetTitle.characters = "Customize Your Plan";
  presetTitle.fontSize = DS.Typography.titleSmall.size;
  presetTitle.fontName = { family: "Inter", style: DS.Typography.titleSmall.weight };
  presetTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  presetSection.appendChild(presetTitle);

  presetSection.appendChild(createPresetChipGroupNode("Number of Days", ["3 days", "5 days", "Full week"], 1));
  presetSection.appendChild(createPresetChipGroupNode("Effort Level", ["Quick & Easy", "Balanced", "Weekend Cooking"], 1));
  presetSection.appendChild(createPresetChipGroupNode("Cuisine Mood", ["Mixed", "Italian", "Mexican", "Asian"], 0));

  frame.appendChild(presetSection);

  // Generate button
  frame.appendChild(createButtonNode("Generate Meal Plan", "primary"));

  page.appendChild(frame);
}

function buildRoutineScreen(page) {
  const frame = createFrameBase("Bedtime Routine", 1260, 0);

  // Feature header
  const header = createFeatureHeaderNode("🌙", "badgeSleep", "Bedtime Routine", "4 steps for peaceful nights");
  frame.appendChild(header);

  // Duration badge
  const durationBadge = createDurationBadgeNode(40, true, "badgeSleep");
  frame.appendChild(durationBadge);

  // Section title
  const sectionTitle = figma.createText();
  sectionTitle.characters = "Tonight's Schedule";
  sectionTitle.fontSize = DS.Typography.titleSmall.size;
  sectionTitle.fontName = { family: "Inter", style: DS.Typography.titleSmall.weight };
  sectionTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  frame.appendChild(sectionTitle);

  // Timeline with sample steps
  const sampleSteps = [
    { timeLabel: "7:00 PM", title: "Bath Time", description: "Warm bath to relax and wind down" },
    { timeLabel: "7:20 PM", title: "Pajamas & Teeth", description: "Put on cozy pajamas and brush teeth" },
    { timeLabel: "7:30 PM", title: "Story Time", description: "Read 1-2 calming stories together" },
    { timeLabel: "7:45 PM", title: "Lights Out", description: "Tuck in with a goodnight kiss" }
  ];

  const timeline = createRoutineTimelineNode(sampleSteps, "badgeSleep");
  frame.appendChild(timeline);

  // Action buttons
  const buttonRow = figma.createFrame();
  buttonRow.name = "Actions";
  buttonRow.layoutMode = "HORIZONTAL";
  buttonRow.primaryAxisSizingMode = "AUTO";
  buttonRow.counterAxisSizingMode = "AUTO";
  buttonRow.itemSpacing = DS.Spacing.sm;
  buttonRow.fills = [];

  buttonRow.appendChild(createButtonNode("Save", "primary"));
  buttonRow.appendChild(createButtonNode("Regenerate", "secondary"));

  frame.appendChild(buttonRow);

  page.appendChild(frame);
}

function buildChoresScreen(page) {
  const frame = createFrameBase("Weekly Chore Chart", 1680, 0);

  // Feature header
  const header = createFeatureHeaderNode("✓", "accent", "Weekly Chores", "Keep your home running smoothly");
  frame.appendChild(header);

  // Preset section
  const presetSection = figma.createFrame();
  presetSection.name = "Preset Section";
  presetSection.layoutMode = "VERTICAL";
  presetSection.primaryAxisSizingMode = "AUTO";
  presetSection.counterAxisSizingMode = "AUTO";
  presetSection.itemSpacing = DS.Spacing.lg;
  presetSection.paddingLeft = DS.Spacing.md;
  presetSection.paddingRight = DS.Spacing.md;
  presetSection.paddingTop = DS.Spacing.md;
  presetSection.paddingBottom = DS.Spacing.md;
  presetSection.cornerRadius = DS.Radius.md;
  presetSection.fills = [{ type: "SOLID", color: DS.Colors.bgPrimary }];

  const presetTitle = figma.createText();
  presetTitle.characters = "Customize Your Schedule";
  presetTitle.fontSize = DS.Typography.titleSmall.size;
  presetTitle.fontName = { family: "Inter", style: DS.Typography.titleSmall.weight };
  presetTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  presetSection.appendChild(presetTitle);

  presetSection.appendChild(createPresetChipGroupNode("Cleaning Intensity", ["Light Week", "Balanced", "Deep Clean"], 1));
  presetSection.appendChild(createPresetChipGroupNode("Days to Include", ["Weekdays Only", "Full Week"], 0));
  presetSection.appendChild(createPresetChipGroupNode("Focus Area", ["General Upkeep", "Kitchen Focus", "Declutter", "Outdoor Tasks"], 0));

  frame.appendChild(presetSection);

  // Generate button
  frame.appendChild(createButtonNode("Generate Schedule", "primary"));

  page.appendChild(frame);
}

function buildSavedItemsScreen(page) {
  const frame = createFrameBase("Saved Items", 2100, 0);

  createTitle(frame, "Saved Items");

  // Filter chips
  const filterRow = figma.createFrame();
  filterRow.name = "Filters";
  filterRow.layoutMode = "HORIZONTAL";
  filterRow.primaryAxisSizingMode = "AUTO";
  filterRow.counterAxisSizingMode = "AUTO";
  filterRow.itemSpacing = DS.Spacing.sm;
  filterRow.fills = [];

  filterRow.appendChild(createPresetChipNode("All", true));
  filterRow.appendChild(createPresetChipNode("Meal Plans", false));
  filterRow.appendChild(createPresetChipNode("Routines", false));
  filterRow.appendChild(createPresetChipNode("Chores", false));

  frame.appendChild(filterRow);

  // Saved item cards
  frame.appendChild(createCardNode("Meal Plan - Nov 28, 2025", "5 recipes · grocery list included", "meal"));
  frame.appendChild(createCardNode("Bedtime Routine - Nov 25, 2025", "4 steps for 4-6 year old", "routine"));

  // Empty state example (commented out - would show when no items)
  // const emptyState = createEmptyStateNode("📁", "No saved items yet", "Save meal plans and routines to access them later");
  // frame.appendChild(emptyState);

  page.appendChild(frame);
}

// ------------------------------
// Design System page (components)
// ------------------------------

function buildDesignSystemPage() {
  const page = getOrCreatePage(DS_PAGE_NAME);
  figma.currentPage = page;

  // Clear existing DS frames
  const framesToRemove = ["Buttons", "Cards", "Chat", "State Components", "Preset Chips", "Feature Headers", "Timeline Components", "Suggestion Components"];
  for (const node of [...page.children]) {
    if (node.type === "FRAME" && framesToRemove.includes(node.name)) {
      node.remove();
    }
  }

  let xOffset = 0;
  const frameSpacing = 400;

  // ========== Buttons frame ==========
  const buttonsFrame = figma.createFrame();
  buttonsFrame.name = "Buttons";
  buttonsFrame.layoutMode = "VERTICAL";
  buttonsFrame.primaryAxisSizingMode = "AUTO";
  buttonsFrame.counterAxisSizingMode = "AUTO";
  buttonsFrame.itemSpacing = DS.Spacing.md;
  buttonsFrame.paddingLeft = DS.Spacing.xl;
  buttonsFrame.paddingRight = DS.Spacing.xl;
  buttonsFrame.paddingTop = DS.Spacing.xl;
  buttonsFrame.paddingBottom = DS.Spacing.xl;
  buttonsFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  buttonsFrame.x = xOffset;
  buttonsFrame.y = 0;

  const btnTitle = figma.createText();
  btnTitle.characters = "Buttons";
  btnTitle.fontSize = DS.Typography.title.size;
  btnTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  btnTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  buttonsFrame.appendChild(btnTitle);

  buttonsFrame.appendChild(createButtonNode("Primary Button", "primary"));
  buttonsFrame.appendChild(createButtonNode("Secondary Button", "secondary"));
  buttonsFrame.appendChild(createButtonNode("Ghost Button", "ghost"));

  page.appendChild(buttonsFrame);
  xOffset += frameSpacing;

  // ========== Cards frame ==========
  const cardsFrame = figma.createFrame();
  cardsFrame.name = "Cards";
  cardsFrame.layoutMode = "VERTICAL";
  cardsFrame.primaryAxisSizingMode = "AUTO";
  cardsFrame.counterAxisSizingMode = "AUTO";
  cardsFrame.itemSpacing = DS.Spacing.md;
  cardsFrame.paddingLeft = DS.Spacing.xl;
  cardsFrame.paddingRight = DS.Spacing.xl;
  cardsFrame.paddingTop = DS.Spacing.xl;
  cardsFrame.paddingBottom = DS.Spacing.xl;
  cardsFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  cardsFrame.x = xOffset;
  cardsFrame.y = 0;

  const cardTitle = figma.createText();
  cardTitle.characters = "Cards";
  cardTitle.fontSize = DS.Typography.title.size;
  cardTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  cardTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  cardsFrame.appendChild(cardTitle);

  cardsFrame.appendChild(createCardNode("Meal Card", "Title + metadata, used in Meal planner.", "meal"));
  cardsFrame.appendChild(createCardNode("Routine Card", "Step time + description, used in Bedtime routine.", "routine"));
  cardsFrame.appendChild(createCardNode("Chore Card", "Day + tasks with assignees.", "chore"));

  page.appendChild(cardsFrame);
  xOffset += frameSpacing;

  // ========== Chat frame ==========
  const chatFrame = figma.createFrame();
  chatFrame.name = "Chat";
  chatFrame.layoutMode = "VERTICAL";
  chatFrame.primaryAxisSizingMode = "AUTO";
  chatFrame.counterAxisSizingMode = "AUTO";
  chatFrame.itemSpacing = DS.Spacing.md;
  chatFrame.paddingLeft = DS.Spacing.xl;
  chatFrame.paddingRight = DS.Spacing.xl;
  chatFrame.paddingTop = DS.Spacing.xl;
  chatFrame.paddingBottom = DS.Spacing.xl;
  chatFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  chatFrame.x = xOffset;
  chatFrame.y = 0;

  const chatTitle = figma.createText();
  chatTitle.characters = "Chat Bubbles";
  chatTitle.fontSize = DS.Typography.title.size;
  chatTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  chatTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  chatFrame.appendChild(chatTitle);

  chatFrame.appendChild(createChatBubbleNode("User message", "user"));
  chatFrame.appendChild(createChatBubbleNode("Assistant reply", "assistant"));

  page.appendChild(chatFrame);
  xOffset += frameSpacing;

  // ========== State Components frame ==========
  const stateFrame = figma.createFrame();
  stateFrame.name = "State Components";
  stateFrame.layoutMode = "VERTICAL";
  stateFrame.primaryAxisSizingMode = "AUTO";
  stateFrame.counterAxisSizingMode = "AUTO";
  stateFrame.itemSpacing = DS.Spacing.lg;
  stateFrame.paddingLeft = DS.Spacing.xl;
  stateFrame.paddingRight = DS.Spacing.xl;
  stateFrame.paddingTop = DS.Spacing.xl;
  stateFrame.paddingBottom = DS.Spacing.xl;
  stateFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  stateFrame.x = xOffset;
  stateFrame.y = 0;

  const stateTitle = figma.createText();
  stateTitle.characters = "State Components";
  stateTitle.fontSize = DS.Typography.title.size;
  stateTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  stateTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  stateFrame.appendChild(stateTitle);

  stateFrame.appendChild(createErrorBannerNode("Could not generate meal plan. Please try again."));
  stateFrame.appendChild(createSuccessBannerNode("Meal plan saved successfully!"));
  stateFrame.appendChild(createLoadingCardNode("Creating your meal plan..."));
  stateFrame.appendChild(createEmptyStateNode("📁", "No saved items yet", "Save meal plans and routines to access them later", "Create Something"));

  page.appendChild(stateFrame);
  xOffset += frameSpacing + 100;

  // ========== Preset Chips frame ==========
  const chipsFrame = figma.createFrame();
  chipsFrame.name = "Preset Chips";
  chipsFrame.layoutMode = "VERTICAL";
  chipsFrame.primaryAxisSizingMode = "AUTO";
  chipsFrame.counterAxisSizingMode = "AUTO";
  chipsFrame.itemSpacing = DS.Spacing.lg;
  chipsFrame.paddingLeft = DS.Spacing.xl;
  chipsFrame.paddingRight = DS.Spacing.xl;
  chipsFrame.paddingTop = DS.Spacing.xl;
  chipsFrame.paddingBottom = DS.Spacing.xl;
  chipsFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  chipsFrame.x = xOffset;
  chipsFrame.y = 0;

  const chipsTitle = figma.createText();
  chipsTitle.characters = "Preset Chips";
  chipsTitle.fontSize = DS.Typography.title.size;
  chipsTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  chipsTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  chipsFrame.appendChild(chipsTitle);

  // Individual chips
  const chipRow = figma.createFrame();
  chipRow.name = "Chip States";
  chipRow.layoutMode = "HORIZONTAL";
  chipRow.primaryAxisSizingMode = "AUTO";
  chipRow.counterAxisSizingMode = "AUTO";
  chipRow.itemSpacing = DS.Spacing.sm;
  chipRow.fills = [];
  chipRow.appendChild(createPresetChipNode("Selected", true));
  chipRow.appendChild(createPresetChipNode("Unselected", false));
  chipsFrame.appendChild(chipRow);

  // Chip group
  chipsFrame.appendChild(createPresetChipGroupNode("Number of Days", ["3 days", "5 days", "7 days"], 1));

  page.appendChild(chipsFrame);
  xOffset += frameSpacing;

  // ========== Feature Headers frame ==========
  const headersFrame = figma.createFrame();
  headersFrame.name = "Feature Headers";
  headersFrame.layoutMode = "VERTICAL";
  headersFrame.primaryAxisSizingMode = "AUTO";
  headersFrame.counterAxisSizingMode = "AUTO";
  headersFrame.itemSpacing = DS.Spacing.xl;
  headersFrame.paddingLeft = DS.Spacing.xl;
  headersFrame.paddingRight = DS.Spacing.xl;
  headersFrame.paddingTop = DS.Spacing.xl;
  headersFrame.paddingBottom = DS.Spacing.xl;
  headersFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  headersFrame.x = xOffset;
  headersFrame.y = 0;

  const headersTitle = figma.createText();
  headersTitle.characters = "Feature Headers";
  headersTitle.fontSize = DS.Typography.title.size;
  headersTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  headersTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  headersFrame.appendChild(headersTitle);

  headersFrame.appendChild(createFeatureHeaderNode("🍴", "badgeFresh", "Meal Planner", "Plan delicious meals for your family"));
  headersFrame.appendChild(createFeatureHeaderNode("🌙", "badgeSleep", "Bedtime Routine", "Create a calming routine for peaceful nights"));
  headersFrame.appendChild(createFeatureHeaderNode("✓", "accent", "Weekly Chores", "Keep your home running smoothly"));

  page.appendChild(headersFrame);
  xOffset += frameSpacing;

  // ========== Timeline Components frame ==========
  const timelineFrame = figma.createFrame();
  timelineFrame.name = "Timeline Components";
  timelineFrame.layoutMode = "VERTICAL";
  timelineFrame.primaryAxisSizingMode = "AUTO";
  timelineFrame.counterAxisSizingMode = "AUTO";
  timelineFrame.itemSpacing = DS.Spacing.xl;
  timelineFrame.paddingLeft = DS.Spacing.xl;
  timelineFrame.paddingRight = DS.Spacing.xl;
  timelineFrame.paddingTop = DS.Spacing.xl;
  timelineFrame.paddingBottom = DS.Spacing.xl;
  timelineFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  timelineFrame.x = xOffset;
  timelineFrame.y = 0;

  const timelineTitle = figma.createText();
  timelineTitle.characters = "Timeline Components";
  timelineTitle.fontSize = DS.Typography.title.size;
  timelineTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  timelineTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  timelineFrame.appendChild(timelineTitle);

  // Duration badges
  const badgesRow = figma.createFrame();
  badgesRow.name = "Duration Badges";
  badgesRow.layoutMode = "HORIZONTAL";
  badgesRow.primaryAxisSizingMode = "AUTO";
  badgesRow.counterAxisSizingMode = "AUTO";
  badgesRow.itemSpacing = DS.Spacing.md;
  badgesRow.fills = [];
  badgesRow.appendChild(createDurationBadgeNode(30, false, "badgeSleep"));
  badgesRow.appendChild(createDurationBadgeNode(45, true, "badgeSleep"));
  timelineFrame.appendChild(badgesRow);

  // Single timeline step
  const stepLabel = figma.createText();
  stepLabel.characters = "Timeline Step Card";
  stepLabel.fontSize = DS.Typography.labelMedium.size;
  stepLabel.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
  stepLabel.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  timelineFrame.appendChild(stepLabel);

  timelineFrame.appendChild(createTimelineStepCardNode("7:00 PM", "Bath Time", "Warm bath to relax and wind down", "badgeSleep"));

  // Mini timeline example
  const timelineLabel = figma.createText();
  timelineLabel.characters = "Timeline View (2 steps)";
  timelineLabel.fontSize = DS.Typography.labelMedium.size;
  timelineLabel.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
  timelineLabel.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  timelineFrame.appendChild(timelineLabel);

  const miniTimeline = createRoutineTimelineNode([
    { timeLabel: "7:30 PM", title: "Story Time", description: "Read a calming story" },
    { timeLabel: "7:45 PM", title: "Lights Out", description: "Tuck in with goodnight kiss" }
  ], "badgeSleep");
  timelineFrame.appendChild(miniTimeline);

  page.appendChild(timelineFrame);
  xOffset += frameSpacing;

  // ========== Suggestion Components frame (Step 45) ==========
  const suggestionsFrame = figma.createFrame();
  suggestionsFrame.name = "Suggestion Components";
  suggestionsFrame.layoutMode = "VERTICAL";
  suggestionsFrame.primaryAxisSizingMode = "AUTO";
  suggestionsFrame.counterAxisSizingMode = "AUTO";
  suggestionsFrame.itemSpacing = DS.Spacing.xl;
  suggestionsFrame.paddingLeft = DS.Spacing.xl;
  suggestionsFrame.paddingRight = DS.Spacing.xl;
  suggestionsFrame.paddingTop = DS.Spacing.xl;
  suggestionsFrame.paddingBottom = DS.Spacing.xl;
  suggestionsFrame.fills = [{ type: "SOLID", color: DS.Colors.bgSurface }];
  suggestionsFrame.x = xOffset;
  suggestionsFrame.y = 0;

  const suggestionsTitle = figma.createText();
  suggestionsTitle.characters = "Suggestion Components";
  suggestionsTitle.fontSize = DS.Typography.title.size;
  suggestionsTitle.fontName = { family: "Inter", style: DS.Typography.title.weight };
  suggestionsTitle.fills = [{ type: "SOLID", color: DS.Colors.textPrimary }];
  suggestionsFrame.appendChild(suggestionsTitle);

  // Suggestion Card examples
  const cardLabel = figma.createText();
  cardLabel.characters = "DSSuggestionCard";
  cardLabel.fontSize = DS.Typography.labelMedium.size;
  cardLabel.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
  cardLabel.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  suggestionsFrame.appendChild(cardLabel);

  suggestionsFrame.appendChild(createSuggestionCardNode(
    "Plan this week's meals",
    "Based on your schedule, now is a great time to plan",
    "🍽️",
    "#22C55E",
    "Plan"
  ));

  suggestionsFrame.appendChild(createSuggestionCardNode(
    "Start bedtime routine",
    "It's almost 7 PM - time to wind down",
    "🌙",
    "#8B5CF6",
    "Start"
  ));

  // Suggestion Pill examples
  const pillLabel = figma.createText();
  pillLabel.characters = "DSSuggestionPill";
  pillLabel.fontSize = DS.Typography.labelMedium.size;
  pillLabel.fontName = { family: "Inter", style: DS.Typography.labelMedium.weight };
  pillLabel.fills = [{ type: "SOLID", color: DS.Colors.textSecondary }];
  suggestionsFrame.appendChild(pillLabel);

  const pillsRow = figma.createFrame();
  pillsRow.name = "Suggestion Pills";
  pillsRow.layoutMode = "HORIZONTAL";
  pillsRow.primaryAxisSizingMode = "AUTO";
  pillsRow.counterAxisSizingMode = "AUTO";
  pillsRow.itemSpacing = DS.Spacing.sm;
  pillsRow.fills = [];
  pillsRow.appendChild(createSuggestionPillNode("Plan meals", "🍽️", "#22C55E"));
  pillsRow.appendChild(createSuggestionPillNode("Bedtime", "🌙", "#8B5CF6"));
  pillsRow.appendChild(createSuggestionPillNode("Chores", "✓", "#2563EB"));
  suggestionsFrame.appendChild(pillsRow);

  page.appendChild(suggestionsFrame);
}

// ------------------------------
// Main run
// ------------------------------

async function run() {
  await loadFonts();

  // 1) App screens page
  const appPage = getOrCreatePage(APP_PAGE_NAME);
  figma.currentPage = appPage;

  // Clear old frames for main screens
  const screensToRemove = ["Home", "AI Chat", "Meal Planner", "Bedtime Routine", "Weekly Chore Chart", "Saved Items"];
  for (const node of [...appPage.children]) {
    if (node.type === "FRAME" && screensToRemove.includes(node.name)) {
      node.remove();
    }
  }

  buildHomeScreen(appPage);
  buildChatScreen(appPage);
  buildMealPlannerScreen(appPage);
  buildRoutineScreen(appPage);
  buildChoresScreen(appPage);
  buildSavedItemsScreen(appPage);

  // 2) Design System page
  buildDesignSystemPage();

  figma.notify("Parenting Assistant UI + Design System generated ✅");
  figma.closePlugin();
}

if (figma.command === "generate-ui" || figma.command === "") {
  run();
} else {
  run();
}
