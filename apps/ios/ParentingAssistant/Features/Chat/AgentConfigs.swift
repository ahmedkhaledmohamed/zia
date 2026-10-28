import SwiftUI

/// Static configuration definitions for chat-only agents
/// Each config defines the chip controls and a prompt builder
enum AgentConfigs {

    /// Look up config by mode hint (returns nil for agents with dedicated views)
    static func forMode(_ mode: String?) -> AgentConfig? {
        switch mode {
        case AssistMode.activities: return activities()
        case AssistMode.school: return school()
        case AssistMode.health: return health()
        case AssistMode.events: return events()
        case AssistMode.travel: return travel()
        default: return nil
        }
    }

    // MARK: - Activities

    static func activities() -> AgentConfig {
        AgentConfig(
            mode: AssistMode.activities,
            icon: "paintpalette.fill",
            iconColor: DS.Colors.featureActivities,
            title: "Plan Activities",
            subtitle: "Fun ideas customized for your family",
            sections: [
                ConfigSection(
                    id: "setting",
                    label: "Setting",
                    options: [
                        ("either", "Either"),
                        ("indoor", "Indoor"),
                        ("outdoor", "Outdoor")
                    ],
                    defaultValue: "either"
                ),
                ConfigSection(
                    id: "energy",
                    label: "Energy Level",
                    options: [
                        ("calm", "Calm"),
                        ("moderate", "Moderate"),
                        ("high", "High Energy")
                    ],
                    defaultValue: "moderate"
                ),
                ConfigSection(
                    id: "prep",
                    label: "Prep Required",
                    options: [
                        ("none", "No Prep"),
                        ("minimal", "Minimal"),
                        ("some", "Some Setup")
                    ],
                    defaultValue: "minimal"
                ),
                ConfigSection(
                    id: "count",
                    label: "Number of Ideas",
                    options: [
                        ("3", "3"),
                        ("5", "5"),
                        ("7", "7")
                    ],
                    defaultValue: "5"
                )
            ],
            ctaLabel: "Get Activity Ideas",
            buildPrompt: { s in
                var goal = "Suggest \(s["count"] ?? "5") fun, age-appropriate activities"

                switch s["setting"] {
                case "indoor": goal += " that can be done indoors"
                case "outdoor": goal += " for outdoors"
                default: goal += " mixing indoor and outdoor options"
                }

                switch s["energy"] {
                case "calm": goal += ". Keep them calm and low-energy"
                case "high": goal += ". Make them high-energy to burn off steam"
                default: goal += " with different energy levels"
                }

                switch s["prep"] {
                case "none": goal += ". Use only what we already have at home — zero prep"
                case "some": goal += ". Some setup or supplies are fine"
                default: goal += ". Keep prep minimal"
                }

                return goal + "."
            }
        )
    }

    // MARK: - School

    static func school() -> AgentConfig {
        AgentConfig(
            mode: AssistMode.school,
            icon: "takeoutbag.and.cup.and.straw.fill",
            iconColor: DS.Colors.featureSchool,
            title: "School Lunch Planning",
            subtitle: "Healthy lunches your kids will actually eat",
            sections: [
                ConfigSection(
                    id: "days",
                    label: "Days to Plan",
                    options: [
                        ("3", "3 days"),
                        ("5", "5 days")
                    ],
                    defaultValue: "5"
                ),
                ConfigSection(
                    id: "prep",
                    label: "Prep Style",
                    options: [
                        ("batch", "Batch Sunday"),
                        ("daily", "Daily Prep"),
                        ("mix", "Mix")
                    ],
                    defaultValue: "mix"
                ),
                ConfigSection(
                    id: "budget",
                    label: "Budget",
                    options: [
                        ("budget", "Budget-Friendly"),
                        ("balanced", "Balanced"),
                        ("nolimit", "No Limit")
                    ],
                    defaultValue: "balanced"
                )
            ],
            ctaLabel: "Plan School Lunches",
            buildPrompt: { s in
                let days = s["days"] ?? "5"
                var goal = "Plan \(days) days of healthy, kid-approved school lunches. Include a main, side, and snack for each day"

                switch s["prep"] {
                case "batch": goal += ". I want to batch-prep everything on Sunday"
                case "daily": goal += ". I'll prep fresh each morning, so keep it quick (under 10 minutes)"
                default: goal += ". A mix of batch-prep and some quick daily assembly"
                }

                switch s["budget"] {
                case "budget": goal += ". Keep it budget-friendly — use simple, affordable ingredients"
                case "nolimit": goal += ". No budget constraints — focus on quality and variety"
                default: goal += ""
                }

                return goal + "."
            }
        )
    }

    // MARK: - Health

    static func health() -> AgentConfig {
        AgentConfig(
            mode: AssistMode.health,
            icon: "chart.bar.fill",
            iconColor: DS.Colors.featureHealth,
            title: "Health & Milestones",
            subtitle: "Track your child's development",
            sections: [
                ConfigSection(
                    id: "focus",
                    label: "Focus Area",
                    options: [
                        ("all", "All Areas"),
                        ("motor", "Motor"),
                        ("language", "Language"),
                        ("social", "Social"),
                        ("cognitive", "Cognitive")
                    ],
                    defaultValue: "all"
                ),
                ConfigSection(
                    id: "detail",
                    label: "Detail Level",
                    options: [
                        ("summary", "Quick Summary"),
                        ("full", "Full Checklist")
                    ],
                    defaultValue: "full"
                )
            ],
            ctaLabel: "Check Milestones",
            buildPrompt: { s in
                var goal = "Give me an age-appropriate developmental milestone checklist for my child"

                switch s["focus"] {
                case "motor": goal += ". Focus specifically on motor skills (gross and fine motor)"
                case "language": goal += ". Focus specifically on language and communication milestones"
                case "social": goal += ". Focus specifically on social and emotional development"
                case "cognitive": goal += ". Focus specifically on cognitive and problem-solving skills"
                default: goal += ". Cover motor, language, social, and cognitive areas"
                }

                switch s["detail"] {
                case "summary": goal += ". Keep it brief — just the key milestones to watch for"
                default: goal += ". Give me a detailed checklist I can work through"
                }

                return goal + "."
            }
        )
    }

    // MARK: - Events

    static func events() -> AgentConfig {
        AgentConfig(
            mode: AssistMode.events,
            icon: "party.popper.fill",
            iconColor: DS.Colors.featureEvents,
            title: "Plan an Event",
            subtitle: "Parties, playdates & celebrations",
            sections: [
                ConfigSection(
                    id: "type",
                    label: "Event Type",
                    options: [
                        ("birthday", "Birthday Party"),
                        ("playdate", "Playdate"),
                        ("holiday", "Holiday Celebration")
                    ],
                    defaultValue: "birthday"
                ),
                ConfigSection(
                    id: "venue",
                    label: "Venue",
                    options: [
                        ("home", "At Home"),
                        ("outdoor", "Park/Outdoor"),
                        ("venue", "Rented Venue")
                    ],
                    defaultValue: "home"
                ),
                ConfigSection(
                    id: "budget",
                    label: "Budget",
                    options: [
                        ("budget", "Budget-Friendly"),
                        ("moderate", "Moderate"),
                        ("splurge", "Go All Out")
                    ],
                    defaultValue: "moderate"
                ),
                ConfigSection(
                    id: "style",
                    label: "Planning Style",
                    options: [
                        ("diy", "DIY"),
                        ("mix", "Mix of DIY & Store"),
                        ("store", "Mostly Store-Bought")
                    ],
                    defaultValue: "mix"
                )
            ],
            ctaLabel: "Plan This Event",
            buildPrompt: { s in
                var goal: String

                switch s["type"] {
                case "playdate":
                    goal = "Help me plan a fun playdate for my child and their friends"
                case "holiday":
                    goal = "Help me plan a family holiday celebration that's fun for the kids"
                default:
                    goal = "Help me plan a fun, age-appropriate birthday party for my child"
                }

                switch s["venue"] {
                case "home": goal += " at home"
                case "outdoor": goal += " at a park or outdoor space"
                case "venue": goal += " at a rented venue"
                default: break
                }

                switch s["budget"] {
                case "budget": goal += ". Keep it budget-friendly"
                case "splurge": goal += ". Budget is flexible — make it special"
                default: goal += ". Keep the budget moderate"
                }

                switch s["style"] {
                case "diy": goal += ". I want to DIY as much as possible"
                case "store": goal += ". I prefer store-bought and ready-made options to save time"
                default: goal += ". A mix of homemade touches and store-bought convenience"
                }

                goal += ". Include activities, a menu, and a supplies checklist."
                return goal
            }
        )
    }

    // MARK: - Travel

    static func travel() -> AgentConfig {
        AgentConfig(
            mode: AssistMode.travel,
            icon: "airplane",
            iconColor: DS.Colors.featureTravel,
            title: "Plan a Trip",
            subtitle: "Packing, activities & travel prep",
            sections: [
                ConfigSection(
                    id: "type",
                    label: "Trip Type",
                    options: [
                        ("road", "Road Trip"),
                        ("flight", "Flight"),
                        ("beach", "Beach"),
                        ("camping", "Camping")
                    ],
                    defaultValue: "road"
                ),
                ConfigSection(
                    id: "duration",
                    label: "Duration",
                    options: [
                        ("weekend", "Weekend"),
                        ("5days", "5 Days"),
                        ("week", "Full Week")
                    ],
                    defaultValue: "weekend"
                ),
                ConfigSection(
                    id: "packing",
                    label: "Packing Style",
                    options: [
                        ("light", "Light & Minimal"),
                        ("moderate", "Moderate"),
                        ("everything", "Prepared for Everything")
                    ],
                    defaultValue: "moderate"
                ),
                ConfigSection(
                    id: "entertainment",
                    label: "Entertainment",
                    options: [
                        ("screenfree", "Screen-Free"),
                        ("minimal", "Minimal Screens"),
                        ("ok", "Screens OK")
                    ],
                    defaultValue: "minimal"
                )
            ],
            ctaLabel: "Plan This Trip",
            buildPrompt: { s in
                let tripType: String
                switch s["type"] {
                case "flight": tripType = "a flight trip"
                case "beach": tripType = "a beach vacation"
                case "camping": tripType = "a camping trip"
                default: tripType = "a road trip"
                }

                let duration: String
                switch s["duration"] {
                case "5days": duration = "5-day"
                case "week": duration = "week-long"
                default: duration = "weekend"
                }

                var goal = "Help me prepare for a \(duration) family \(tripType) with kids"

                switch s["packing"] {
                case "light": goal += ". I want to pack light — only the essentials"
                case "everything": goal += ". I like to be fully prepared — include everything we might need"
                default: goal += ""
                }

                switch s["entertainment"] {
                case "screenfree": goal += ". Keep all activity suggestions screen-free"
                case "ok": goal += ". Screens are fine for travel entertainment"
                default: goal += ". Minimize screen time but some is OK for long stretches"
                }

                goal += ". Include a packing checklist, travel activity ideas, and a day-of schedule."
                return goal
            }
        )
    }
}
