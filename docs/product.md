# Current Zia priorities

Zia's near-term focus is a useful family meal workflow: generate a feasible plan, save it, shop from the same recipes and quantities, and maintain understandable pantry state. Household context, allergies, servings and provenance must remain visible in that flow.

The public backend reflects a free application with purchases disabled. Historical monetization roadmaps are not current implementation requirements. Store release state is independent of repository merges; a successful backend deployment does not distribute the new iOS or Android code.

Next product verification should cover the complete authenticated meal-to-pantry journey on iOS, usability feedback from an explicitly prepared TestFlight build, and Android parity. Android API models now have shared checks for numeric quantities and item arrays, but the existing Android UI does not yet implement the complete iOS workflow. Unknown outbound quantities and the wider Android request/response surface still need parity work.

Recipe/source quality, measured model quality and latency, orchestration context, and evaluation scheduling remain follow-up areas. Existing project-authored cooking methods have not been kitchen-tested. Do not interpret structural contract checks as proof of meal quality or safety. Paid model evaluations and production data work require explicit scope.

Historical planning and prompts remain in the archived business repository. Maintain current decisions here rather than copying the historical task-by-task prompt archive into the active source tree.
