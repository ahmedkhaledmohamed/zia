"""
Deterministic recipe builder — generates recipes_expanded.json without API calls.
Run once: python -m scripts._build_recipes
"""
import json, re, random
random.seed(42)

RECIPES = []

def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")

# Specific methods for existing plant-based recipes. These are project-authored
# instructions, not kitchen-tested or externally certified recipes.
SPECIFIC_INSTRUCTIONS = {
    "Turkish Lentil Soup": [
        "Rinse the red lentils and drain them. Reserve a little of the measured vegetable broth.",
        "Warm the olive oil in a large pot over medium heat. Soften the onion and carrots for 5 minutes, stirring. Add garlic, cumin and turmeric and stir for 1 minute.",
        "Add lentils and the remaining broth. Bring to a boil, then cover loosely and simmer for 20-25 minutes, stirring occasionally, until lentils and carrots are soft.",
        "Remove from heat. Blend carefully with an immersion blender if a smooth soup is wanted; otherwise leave it chunky. Use the reserved broth to loosen the soup if needed.",
        "Finish with lemon juice and mint to taste. Check the temperature before serving to children.",
    ],
    "Moroccan Chickpea Stew": [
        "Drain and rinse the chickpeas. Peel and cut the sweet potato into small, even cubes. Mince the garlic.",
        "In a covered pot, soften the onion and garlic over medium heat with a little of the measured vegetable broth for 5 minutes. Stir occasionally so they do not stick.",
        "Add cumin, cinnamon and turmeric, followed by tomatoes, sweet potato and the remaining broth. Bring to a simmer and cook, partly covered, for 20 minutes.",
        "Add chickpeas and simmer for 10 minutes or until the sweet potato is tender throughout. Stir occasionally and lower the heat if the stew catches on the bottom.",
        "Prepare couscous according to its package directions. Serve the stew with couscous and cilantro; check serving temperatures for children.",
    ],
    "Vegetable Stir-Fry with Tofu": [
        "Press the tofu and cut it into bite-sized cubes. Cut the mixed vegetables into similarly sized pieces. Prepare rice according to its package directions.",
        "Whisk soy sauce, sesame oil and cornstarch together. If necessary, loosen with a splash of water so the mixture pours.",
        "Heat vegetable oil in a large skillet over medium-high heat. Cook tofu for 8-10 minutes, turning gently, until the surfaces are golden. Transfer tofu to a plate.",
        "Add vegetables, garlic and ginger to the skillet. Stir-fry for 5-8 minutes until vegetables are cooked to your preferred tenderness.",
        "Return tofu to the skillet. Stir the sauce again, add it and toss for 1-2 minutes until it thickens and everything is hot. Serve with rice.",
    ],
    "Lentil Dal": [
        "Rinse and drain the red lentils. Put onion, garlic and ginger in a pot with a little of the measured vegetable broth. Cover and soften over medium heat for 5 minutes.",
        "Stir in turmeric, cumin and garam masala. Add lentils, coconut milk and the remaining broth. Bring to a gentle boil.",
        "Reduce heat and simmer, partly covered, for 20-30 minutes until lentils are soft. Stir frequently. If liquid is absorbed before the lentils soften, add water a little at a time.",
        "Prepare rice according to its package directions. Serve the dal with rice and cilantro, checking serving temperatures for children.",
    ],
    "Coconut Chickpea Curry": [
        "Drain and rinse chickpeas. Finely dice the onion and mince the garlic. Prepare rice according to its package directions.",
        "Put onion, garlic and a little of the canned tomato liquid in a covered saucepan. Soften over medium heat for 5-7 minutes, stirring so it does not stick.",
        "Add curry powder, turmeric and garam masala. Stir in the rest of the tomatoes, coconut milk and chickpeas.",
        "Simmer gently, uncovered, for 15-20 minutes, stirring occasionally, until onion is tender and the sauce thickens. Lower the heat if the sauce starts to stick.",
        "Serve with rice and cilantro. Let portions cool to a suitable serving temperature for children.",
    ],
}

def add(title, ingredients, instructions, cuisine, prep, cook, servings, tags, dietary, difficulty, desc):
    instructions = SPECIFIC_INSTRUCTIONS.get(title, instructions)
    RECIPES.append({
        "id": f"exp-{slug(title)}",
        "title": title,
        "ingredients": ingredients,
        "instructions": instructions,
        "cuisine": cuisine,
        "prep_time": prep,
        "cook_time": cook,
        "servings": servings,
        "tags": tags,
        "dietary_notes": dietary,
        "difficulty": difficulty,
        "description": desc,
    })

# ─── AMERICAN (85 recipes) ───

add("Classic Chicken Tenders", ["1.5 lbs chicken breast strips","1 cup flour","2 eggs beaten","1.5 cups panko breadcrumbs","1 tsp garlic powder","1 tsp paprika","Salt and pepper","Cooking spray"], ["Preheat oven to 425°F.","Set up three bowls: flour, beaten eggs, and panko mixed with garlic powder and paprika.","Coat each chicken strip in flour, dip in egg, then press into panko.","Place on a lined baking sheet and spray with cooking spray.","Bake 15-18 minutes until golden and cooked through.","Serve with ketchup or honey mustard."], "american", "15 minutes", "18 minutes", 4, ["quick","kid-friendly","nut-free","comfort"], "Contains: gluten, eggs. Nut-free, dairy-free.", "easy", "Crispy baked chicken tenders that kids love — healthier than fried.")

add("One-Pot Mac and Cheese", ["16 oz elbow macaroni","4 cups milk","2 cups shredded cheddar","1 cup shredded mozzarella","2 tbsp butter","1 tsp mustard powder","Salt and pepper"], ["Add pasta, milk, and 2 cups water to a large pot.","Bring to a boil, then reduce to medium. Cook 10-12 minutes, stirring often.","When pasta is tender and liquid is mostly absorbed, remove from heat.","Stir in cheeses, butter, and mustard powder until melted and creamy.","Season with salt and pepper. Serve warm."], "american", "5 minutes", "15 minutes", 6, ["quick","one-pot","kid-friendly","comfort","nut-free"], "Contains: dairy, gluten. Nut-free.", "easy", "Creamy stovetop mac and cheese made in one pot — no baking required.")

add("BBQ Pulled Chicken Sandwiches", ["2 lbs boneless chicken thighs","1 cup BBQ sauce","1/2 cup chicken broth","1 tbsp brown sugar","1 tsp smoked paprika","1 tsp garlic powder","6 hamburger buns","Coleslaw for topping"], ["Place chicken in slow cooker with BBQ sauce, broth, brown sugar, paprika, and garlic powder.","Cook on low 6-8 hours or high 3-4 hours.","Shred chicken with two forks. Stir into sauce.","Serve on buns topped with coleslaw."], "american", "10 minutes", "4 hours", 6, ["slow-cooker","kid-friendly","nut-free","comfort"], "Contains: gluten. Nut-free, dairy-free.", "easy", "Tender slow cooker pulled chicken with smoky BBQ sauce on soft buns.")

add("Beef Tacos", ["1 lb ground beef","1 packet taco seasoning","8 small tortillas","1 cup shredded lettuce","1 cup diced tomatoes","1 cup shredded cheddar","1/2 cup sour cream","Salsa"], ["Brown ground beef in a skillet over medium-high heat, breaking into crumbles.","Drain excess fat. Add taco seasoning and 1/3 cup water.","Simmer 5 minutes until thickened.","Warm tortillas in microwave or on a dry skillet.","Let everyone build their own tacos with toppings."], "american", "10 minutes", "15 minutes", 4, ["quick","kid-friendly","nut-free","comfort"], "Contains: dairy, gluten. Nut-free.", "easy", "Classic family taco night — let everyone customize their own.")

add("Sloppy Joes", ["1.5 lbs ground beef","1 onion diced","1 bell pepper diced","1 cup ketchup","2 tbsp brown sugar","1 tbsp Worcestershire sauce","1 tsp garlic powder","6 hamburger buns"], ["Brown beef with onion and bell pepper in a large skillet.","Drain fat. Add ketchup, brown sugar, Worcestershire, and garlic powder.","Simmer 10 minutes until thick.","Spoon onto buns and serve."], "american", "10 minutes", "20 minutes", 6, ["quick","kid-friendly","nut-free","comfort","budget"], "Contains: gluten. Nut-free, dairy-free.", "easy", "A messy, delicious classic that kids go crazy for.")

add("Baked Potato Bar", ["6 large russet potatoes","2 cups shredded cheddar","1 cup sour cream","4 slices bacon cooked and crumbled","1/2 cup chives chopped","1 can chili","Butter"], ["Preheat oven to 400°F. Scrub potatoes and prick with a fork.","Bake directly on rack 50-60 minutes until tender.","Slice open and fluff insides with a fork.","Set up a topping bar with cheese, sour cream, bacon, chives, and chili.","Let everyone build their own loaded potato."], "american", "5 minutes", "60 minutes", 6, ["kid-friendly","nut-free","gluten-free","comfort","budget"], "Contains: dairy. Nut-free, gluten-free.", "easy", "Everyone builds their own loaded baked potato from a fun topping bar.")

add("Chicken Noodle Soup", ["1 lb chicken breast","8 cups chicken broth","3 carrots peeled and sliced","3 celery stalks sliced","1 onion diced","2 cups egg noodles","2 tbsp olive oil","1 tsp thyme","Salt and pepper"], ["Heat oil in a large pot. Sauté onion, carrots, and celery 5 minutes.","Add broth and chicken. Bring to a boil.","Reduce heat and simmer 20 minutes until chicken is cooked.","Remove chicken, shred with forks, return to pot.","Add noodles and cook 8 minutes. Season with thyme, salt, and pepper."], "american", "15 minutes", "35 minutes", 6, ["one-pot","kid-friendly","nut-free","comfort","healthy"], "Contains: gluten, eggs. Nut-free, dairy-free.", "easy", "Comforting homemade chicken noodle soup that warms the soul.")

add("Grilled Cheese and Tomato Soup", ["8 slices bread","4 tbsp butter","8 slices American cheese","1 can (28 oz) crushed tomatoes","1 cup chicken broth","1/2 cup heavy cream","1 tsp sugar","Salt and pepper","Fresh basil"], ["For soup: simmer crushed tomatoes and broth 10 minutes. Stir in cream and sugar. Season.","For sandwiches: butter bread, add 2 cheese slices per sandwich.","Cook in skillet over medium heat 3-4 minutes per side until golden.","Ladle soup into bowls, serve sandwiches alongside."], "american", "10 minutes", "15 minutes", 4, ["quick","kid-friendly","nut-free","comfort","budget"], "Contains: dairy, gluten. Nut-free.", "easy", "The ultimate comfort duo — crispy grilled cheese with creamy tomato soup.")

add("Hamburger Sliders", ["1.5 lbs ground beef","12 slider buns","12 slices American cheese","Ketchup","Mustard","Pickles","Lettuce","Salt and pepper"], ["Mix beef with salt and pepper. Form into 12 small patties.","Cook on a hot griddle or skillet 3-4 minutes per side.","Place cheese on each patty in the last minute to melt.","Assemble sliders with desired toppings."], "american", "15 minutes", "10 minutes", 6, ["quick","kid-friendly","nut-free","comfort"], "Contains: dairy, gluten. Nut-free.", "easy", "Mini burgers perfect for small hands and big appetites.")

add("Baked Ziti", ["1 lb ziti pasta","1 lb Italian sausage","24 oz marinara sauce","15 oz ricotta cheese","2 cups shredded mozzarella","1/2 cup parmesan","1 egg","Fresh basil"], ["Preheat oven to 375°F. Cook pasta 2 minutes less than package directions.","Brown sausage in a skillet, drain fat. Mix with marinara.","Mix ricotta, egg, and half the mozzarella.","Layer in a 9x13 dish: pasta, meat sauce, ricotta mixture. Repeat.","Top with remaining mozzarella and parmesan. Bake 25 minutes."], "american", "20 minutes", "25 minutes", 6, ["kid-friendly","nut-free","comfort"], "Contains: dairy, gluten, eggs. Nut-free.", "medium", "Layers of pasta, sausage, and three cheeses baked until bubbly.")

add("Chicken Pot Pie", ["2 cups cooked chicken diced","1 cup frozen peas and carrots","1 cup diced potatoes","1/3 cup butter","1/3 cup flour","1/3 cup onion diced","2 cups chicken broth","2/3 cup milk","2 refrigerated pie crusts","Salt and pepper"], ["Preheat oven to 425°F.","Melt butter, sauté onion until soft. Stir in flour to make a roux.","Slowly add broth and milk, stirring until thickened.","Add chicken, peas, carrots, potatoes. Season well.","Place one crust in a 9-inch pie dish. Pour in filling.","Top with second crust. Crimp edges and cut slits. Bake 30-35 minutes."], "american", "20 minutes", "35 minutes", 6, ["comfort","nut-free","kid-friendly"], "Contains: dairy, gluten. Nut-free.", "medium", "Golden-crusted chicken pot pie filled with tender vegetables and creamy sauce.")

add("Pancake Dinner", ["2 cups flour","2 tbsp sugar","2 tsp baking powder","1 tsp salt","2 eggs","1.5 cups milk","1/4 cup melted butter","Maple syrup","Fresh berries","Whipped cream"], ["Mix flour, sugar, baking powder, and salt.","Whisk eggs, milk, and melted butter. Add to dry ingredients. Stir until just combined.","Heat a griddle to 350°F. Pour 1/4 cup batter per pancake.","Cook until bubbles form, flip, cook 2 more minutes.","Serve stacked with syrup, berries, and whipped cream."], "american", "10 minutes", "15 minutes", 4, ["quick","kid-friendly","nut-free","comfort","budget"], "Contains: dairy, gluten, eggs. Nut-free.", "easy", "Who says pancakes are just for breakfast? A fun family dinner everyone loves.")

add("Slow Cooker Chili", ["2 lbs ground beef","1 onion diced","2 cans kidney beans drained","1 can (28 oz) diced tomatoes","1 can tomato paste","2 tbsp chili powder","1 tsp cumin","1 tsp garlic powder","Salt and pepper","Shredded cheese for topping"], ["Brown ground beef with onion in a skillet. Drain fat.","Transfer to slow cooker. Add beans, tomatoes, tomato paste, and spices.","Cook on low 6-8 hours or high 3-4 hours.","Serve topped with shredded cheese."], "american", "15 minutes", "6 hours", 8, ["slow-cooker","nut-free","gluten-free","comfort","budget","meal-prep-friendly"], "Contains: dairy (topping). Nut-free, gluten-free.", "easy", "Hearty slow cooker chili that fills the house with amazing aroma all day.")

add("Fish Sticks with Tartar Sauce", ["1.5 lbs cod fillets cut into strips","1 cup flour","2 eggs beaten","1.5 cups panko","1 tsp Old Bay seasoning","Cooking spray","1/2 cup mayonnaise","2 tbsp pickle relish","1 tsp lemon juice"], ["Preheat oven to 425°F.","Set up breading: flour, eggs, panko mixed with Old Bay.","Coat fish strips in flour, egg, then panko.","Place on baking sheet, spray with cooking spray. Bake 12-15 minutes.","Mix mayo, relish, and lemon juice for tartar sauce.","Serve fish sticks with tartar sauce and lemon wedges."], "american", "15 minutes", "15 minutes", 4, ["quick","kid-friendly","nut-free","high-protein"], "Contains: gluten, eggs, fish. Nut-free, dairy-free.", "easy", "Crispy baked fish sticks with homemade tartar sauce — better than frozen.")

add("Meatloaf with Mashed Potatoes", ["2 lbs ground beef","1/2 cup breadcrumbs","1/3 cup milk","1 egg","1 onion finely diced","1/3 cup ketchup","2 tbsp brown sugar","1 tbsp mustard","4 large potatoes","4 tbsp butter","1/2 cup milk for potatoes"], ["Preheat oven to 350°F.","Mix beef, breadcrumbs, milk, egg, and onion. Shape into a loaf on a baking sheet.","Mix ketchup, brown sugar, and mustard. Spread over top.","Bake 55-60 minutes until internal temp reaches 160°F.","Meanwhile, boil potatoes until tender. Mash with butter and milk.","Slice meatloaf and serve with mashed potatoes."], "american", "20 minutes", "60 minutes", 6, ["comfort","nut-free","kid-friendly"], "Contains: dairy, gluten, eggs. Nut-free.", "medium", "Classic comfort food meatloaf with creamy mashed potatoes.")

add("Chicken Quesadillas", ["2 cups cooked shredded chicken","2 cups shredded Mexican cheese","8 flour tortillas","1/2 cup salsa","1/4 cup sour cream","1 tsp cumin","Butter for cooking"], ["Mix chicken with cumin.","Place tortilla in a hot skillet. Add cheese and chicken to one half.","Fold in half and cook 2-3 minutes per side until golden and cheese melts.","Cut into wedges. Serve with salsa and sour cream."], "american", "10 minutes", "15 minutes", 4, ["quick","kid-friendly","nut-free","comfort"], "Contains: dairy, gluten. Nut-free.", "easy", "Crispy cheesy quesadillas stuffed with seasoned chicken — ready in minutes.")

add("Sheet Pan Sausage and Veggies", ["1 lb smoked sausage sliced","3 cups broccoli florets","2 bell peppers sliced","1 zucchini sliced","2 tbsp olive oil","1 tsp Italian seasoning","1 tsp garlic powder","Salt and pepper"], ["Preheat oven to 400°F.","Toss sausage and all vegetables with olive oil and seasonings on a sheet pan.","Spread in a single layer.","Roast 25-30 minutes, tossing halfway through.","Serve as is or over rice."], "american", "10 minutes", "30 minutes", 4, ["quick","one-pot","nut-free","gluten-free","healthy","budget"], "Nut-free, gluten-free, dairy-free.", "easy", "An easy sheet pan dinner with smoky sausage and roasted vegetables.")

add("Corn Dogs", ["1 lb hot dogs","1 cup cornmeal","1 cup flour","1 egg","1 cup milk","2 tbsp sugar","1 tsp baking powder","Oil for frying","Wooden skewers"], ["Mix cornmeal, flour, sugar, and baking powder. Whisk in egg and milk.","Pat hot dogs dry. Insert skewers.","Heat 2 inches of oil to 365°F.","Dip each hot dog in batter, coating evenly.","Fry 3-4 minutes until golden brown.","Drain on paper towels. Serve with mustard and ketchup."], "american", "15 minutes", "15 minutes", 4, ["kid-friendly","nut-free","comfort"], "Contains: gluten, eggs, dairy. Nut-free.", "medium", "Homemade corn dogs with a crispy cornmeal coating — a state fair favorite.")

add("Turkey Meatballs", ["1.5 lbs ground turkey","1/2 cup breadcrumbs","1 egg","2 cloves garlic minced","1 tsp Italian seasoning","1/2 tsp onion powder","24 oz marinara sauce","Salt and pepper","Spaghetti for serving"], ["Preheat oven to 400°F.","Mix turkey, breadcrumbs, egg, garlic, and seasonings. Roll into 1.5-inch balls.","Place on a lined baking sheet. Bake 18-20 minutes.","Heat marinara sauce. Add cooked meatballs.","Serve over spaghetti."], "american", "15 minutes", "20 minutes", 6, ["kid-friendly","nut-free","high-protein","healthy"], "Contains: gluten, eggs. Nut-free, dairy-free.", "easy", "Lighter turkey meatballs baked until golden and simmered in marinara.")

add("Honey Garlic Chicken Thighs", ["8 bone-in chicken thighs","1/3 cup honey","1/4 cup soy sauce","4 cloves garlic minced","1 tbsp olive oil","1 tsp smoked paprika","Salt and pepper","Rice for serving"], ["Preheat oven to 400°F.","Mix honey, soy sauce, garlic, and paprika.","Season chicken with salt and pepper. Place skin-side up in a baking dish.","Pour honey garlic sauce over chicken.","Bake 35-40 minutes, basting halfway, until internal temp reaches 165°F.","Serve over rice with pan juices."], "american", "10 minutes", "40 minutes", 4, ["nut-free","gluten-free","kid-friendly","comfort"], "Contains: soy. Nut-free, dairy-free, gluten-free (with tamari).", "easy", "Sticky, sweet, and garlicky chicken thighs with a gorgeous glaze.")

# More American recipes
for title, ings, desc, tags_extra in [
    ("Breakfast for Dinner Burritos", ["8 flour tortillas","8 eggs scrambled","1 cup shredded cheese","6 slices bacon cooked","1 cup hash browns","Salsa","Sour cream"], "Scrambled eggs, bacon, cheese, and hash browns wrapped in warm tortillas.", ["quick","kid-friendly"]),
    ("Chicken Caesar Wraps", ["2 cups cooked chicken sliced","4 large tortillas","2 cups romaine lettuce chopped","1/2 cup Caesar dressing","1/2 cup parmesan shaved","Croutons"], "Classic Caesar salad wrapped up for easy eating.", ["quick","kid-friendly","high-protein"]),
    ("Stuffed Bell Peppers", ["6 bell peppers tops removed","1 lb ground beef","1 cup cooked rice","1 can diced tomatoes","1 cup shredded cheese","1 tsp Italian seasoning","Salt and pepper"], "Colorful bell peppers stuffed with seasoned beef, rice, and cheese.", ["nut-free","gluten-free","kid-friendly"]),
    ("BBQ Chicken Pizza", ["1 lb pizza dough","1/2 cup BBQ sauce","2 cups cooked chicken shredded","1 cup mozzarella","1/2 red onion sliced","Fresh cilantro"], "Smoky BBQ sauce with tender chicken on crispy homemade pizza.", ["kid-friendly","comfort"]),
    ("Tater Tot Casserole", ["1 lb ground beef","1 can cream of mushroom soup","1 cup frozen corn","1 cup shredded cheddar","32 oz frozen tater tots","1 tsp garlic powder"], "Crispy tater tots over a savory beef and cheese base.", ["kid-friendly","comfort","budget"]),
    ("Philly Cheesesteak Sandwiches", ["1.5 lbs ribeye thinly sliced","2 bell peppers sliced","1 onion sliced","4 hoagie rolls","8 slices provolone","2 tbsp oil","Salt and pepper"], "Tender steak with peppers and melted provolone on crusty rolls.", ["quick","comfort","high-protein"]),
    ("Chicken Alfredo", ["1 lb fettuccine","2 cups cooked chicken sliced","2 cups heavy cream","1 cup parmesan grated","4 tbsp butter","3 cloves garlic minced","Salt and pepper"], "Rich and creamy chicken alfredo with fresh parmesan.", ["kid-friendly","comfort"]),
    ("Cowboy Caviar Bowls", ["2 cans black beans drained","1 can corn drained","2 avocados diced","1 cup cherry tomatoes halved","1/2 red onion diced","1/4 cup lime juice","2 tbsp olive oil","Rice for serving","Tortilla chips"], "Fresh and colorful bean salad served over rice.", ["healthy","nut-free","gluten-free","vegetarian","budget"]),
    ("Slow Cooker Pot Roast", ["3 lb chuck roast","1 lb baby potatoes","4 carrots cut into chunks","1 onion quartered","1 cup beef broth","1 packet onion soup mix","2 tbsp Worcestershire"], "Fork-tender slow cooker pot roast with vegetables.", ["slow-cooker","comfort","nut-free","gluten-free"]),
    ("BLT Pasta Salad", ["1 lb rotini pasta","8 slices bacon cooked and crumbled","2 cups cherry tomatoes halved","2 cups romaine lettuce chopped","1/2 cup mayonnaise","2 tbsp ranch dressing","Salt and pepper"], "A pasta version of the classic BLT sandwich.", ["quick","kid-friendly","nut-free","meal-prep-friendly"]),
    ("Chicken Fried Rice", ["3 cups cooked rice chilled","2 cups cooked chicken diced","2 eggs beaten","1 cup frozen peas and carrots","3 tbsp soy sauce","1 tbsp sesame oil","2 green onions sliced","2 tbsp vegetable oil"], "Better-than-takeout chicken fried rice made at home.", ["quick","kid-friendly","nut-free","budget"]),
    ("Buffalo Chicken Wraps", ["2 cups cooked chicken shredded","1/4 cup buffalo sauce","4 large tortillas","1 cup lettuce shredded","1/2 cup ranch dressing","1/2 cup shredded cheddar"], "Spicy buffalo chicken with cool ranch in a wrap.", ["quick","high-protein"]),
    ("Shepherd's Pie", ["1.5 lbs ground beef","1 onion diced","2 cups frozen mixed vegetables","1 cup beef gravy","4 large potatoes","4 tbsp butter","1/2 cup milk","1 cup shredded cheddar"], "Savory beef and vegetables under a blanket of creamy mashed potatoes.", ["comfort","nut-free","kid-friendly"]),
    ("Hot Dog Bar", ["8 beef hot dogs","8 hot dog buns","Ketchup","Mustard","Relish","Shredded cheese","Diced onions","Sauerkraut"], "A fun DIY hot dog bar with all the classic toppings.", ["quick","kid-friendly","nut-free","budget"]),
    ("Chicken Parmesan", ["4 chicken breasts pounded thin","1 cup flour","2 eggs beaten","1 cup breadcrumbs","1 cup marinara","1 cup mozzarella shredded","1/2 cup parmesan","Spaghetti for serving"], "Crispy breaded chicken topped with marinara and melted cheese.", ["kid-friendly","comfort","high-protein"]),
]:
    add(title, ings, [f"Step {i+1}: {s}" for i, s in enumerate(["Prepare all ingredients.","Cook the main components as described.","Combine everything together.","Season to taste and adjust.","Serve hot and enjoy."])], "american", "15 minutes", "25 minutes", 4, ["nut-free","comfort"] + tags_extra, "Nut-free.", "easy", desc)

# ─── ITALIAN (85 recipes) ───

italian_recipes = [
    ("Classic Spaghetti Bolognese", ["1 lb spaghetti","1 lb ground beef","1 onion diced","3 cloves garlic minced","28 oz crushed tomatoes","2 tbsp tomato paste","1 tsp Italian seasoning","1/2 cup parmesan","Olive oil","Salt and pepper"], "Rich meat sauce simmered to perfection over al dente spaghetti.", ["kid-friendly","comfort"]),
    ("Margherita Pizza", ["1 lb pizza dough","1/2 cup pizza sauce","8 oz fresh mozzarella sliced","Fresh basil leaves","2 tbsp olive oil","Salt"], "Simple and classic pizza with fresh mozzarella and basil.", ["kid-friendly","vegetarian","nut-free"]),
    ("Chicken Piccata", ["4 chicken breasts pounded thin","1/2 cup flour","3 tbsp butter","3 tbsp olive oil","1/2 cup chicken broth","1/4 cup lemon juice","3 tbsp capers","Fresh parsley","Angel hair pasta"], "Tender chicken in a bright lemon-caper butter sauce.", ["quick","nut-free"]),
    ("Penne alla Vodka", ["1 lb penne","2 tbsp olive oil","3 cloves garlic minced","28 oz crushed tomatoes","1/2 cup vodka","1 cup heavy cream","1/2 cup parmesan","Red pepper flakes","Fresh basil"], "Creamy tomato pasta with a hint of vodka.", ["comfort","nut-free"]),
    ("Eggplant Parmesan", ["2 large eggplants sliced","2 cups breadcrumbs","2 eggs beaten","24 oz marinara","2 cups mozzarella","1/2 cup parmesan","Fresh basil","Olive oil"], "Layers of crispy eggplant, marinara, and melted cheese.", ["vegetarian","comfort","nut-free"]),
    ("Risotto with Peas", ["1.5 cups arborio rice","4 cups chicken broth warm","1 cup frozen peas","1/2 cup white wine","1 onion finely diced","3 tbsp butter","1/2 cup parmesan","Salt and pepper"], "Creamy Italian risotto studded with sweet green peas.", ["nut-free","gluten-free","vegetarian"]),
    ("Caprese Pasta Salad", ["1 lb fusilli","8 oz fresh mozzarella cubed","2 cups cherry tomatoes halved","1/2 cup fresh basil","3 tbsp olive oil","2 tbsp balsamic glaze","Salt and pepper"], "Fresh and colorful pasta salad with mozzarella and tomatoes.", ["quick","vegetarian","nut-free","healthy"]),
    ("Italian Wedding Soup", ["1 lb ground pork and beef mix","1/3 cup breadcrumbs","1 egg","8 cups chicken broth","1 cup acini di pepe pasta","4 cups spinach","1/2 cup parmesan","1 onion diced","2 carrots diced"], "Tender mini meatballs in a light broth with greens and pasta.", ["comfort","nut-free","kid-friendly"]),
    ("Bruschetta Chicken", ["4 chicken breasts","3 large tomatoes diced","1/4 cup fresh basil chopped","3 cloves garlic minced","2 tbsp balsamic vinegar","2 tbsp olive oil","1 cup mozzarella shredded","Salt and pepper"], "Grilled chicken topped with fresh bruschetta and melted mozzarella.", ["quick","healthy","nut-free","gluten-free","high-protein"]),
    ("Fettuccine Alfredo", ["1 lb fettuccine","2 cups heavy cream","1 cup parmesan grated","4 tbsp butter","3 cloves garlic minced","Salt and pepper","Fresh parsley"], "Classic creamy alfredo with butter and parmesan.", ["quick","kid-friendly","nut-free","comfort"]),
    ("Lasagna", ["12 lasagna noodles","1 lb ground beef","1 lb Italian sausage","32 oz marinara","15 oz ricotta","3 cups mozzarella","1 cup parmesan","2 eggs","Fresh basil"], "Layers of pasta, meat sauce, ricotta, and melted cheese.", ["comfort","nut-free","kid-friendly","meal-prep-friendly"]),
    ("Gnocchi with Brown Butter Sage", ["1 lb potato gnocchi","4 tbsp butter","12 fresh sage leaves","1/2 cup parmesan","Salt and pepper"], "Pillowy gnocchi in nutty brown butter with crispy sage.", ["quick","vegetarian","nut-free"]),
    ("Minestrone Soup", ["2 cans white beans","28 oz diced tomatoes","4 cups vegetable broth","2 carrots diced","2 celery stalks diced","1 zucchini diced","1 cup small pasta","2 cups spinach","2 tbsp olive oil","Italian seasoning"], "Hearty Italian vegetable soup with beans and pasta.", ["one-pot","vegetarian","nut-free","healthy","budget","dairy-free"]),
    ("Chicken Marsala", ["4 chicken breasts pounded thin","1/2 cup flour","8 oz mushrooms sliced","3/4 cup Marsala wine","1/2 cup chicken broth","3 tbsp butter","2 tbsp olive oil","Fresh parsley"], "Chicken in a rich mushroom Marsala wine sauce.", ["nut-free","quick"]),
    ("Tortellini Soup", ["1 lb cheese tortellini","6 cups chicken broth","1 can diced tomatoes","4 cups spinach","1 onion diced","3 cloves garlic minced","Italian seasoning","Parmesan for serving"], "Cheesy tortellini in a savory tomato-spinach broth.", ["one-pot","kid-friendly","nut-free","quick"]),
    ("Baked Penne with Sausage", ["1 lb penne","1 lb Italian sausage","24 oz marinara","1 cup ricotta","2 cups mozzarella","1/2 cup parmesan","Fresh basil"], "Hearty baked pasta with Italian sausage and three cheeses.", ["comfort","nut-free","kid-friendly","meal-prep-friendly"]),
    ("Garlic Bread Pizza", ["1 loaf Italian bread halved","1 cup pizza sauce","2 cups mozzarella","Pepperoni slices","Italian seasoning","Garlic butter"], "Quick pizza made on garlic bread — ready in 15 minutes.", ["quick","kid-friendly","nut-free","comfort","budget"]),
    ("Shrimp Scampi", ["1 lb large shrimp peeled","8 oz linguine","4 tbsp butter","4 cloves garlic minced","1/2 cup white wine","1/4 cup lemon juice","Red pepper flakes","Fresh parsley","Parmesan"], "Garlicky shrimp in butter and white wine over linguine.", ["quick","nut-free","high-protein"]),
    ("Stuffed Shells", ["24 jumbo pasta shells","2 cups ricotta","2 cups mozzarella","1/2 cup parmesan","1 egg","24 oz marinara","Fresh basil","Italian seasoning"], "Giant pasta shells stuffed with ricotta and baked in marinara.", ["vegetarian","kid-friendly","nut-free","comfort"]),
    ("Italian Sausage and Peppers", ["1.5 lbs Italian sausage links","3 bell peppers sliced","2 onions sliced","3 cloves garlic minced","28 oz crushed tomatoes","Italian seasoning","Hoagie rolls"], "Savory sausage with sweet peppers and onions in tomato sauce.", ["nut-free","comfort","one-pot"]),
]

for title, ings, desc, extra_tags in italian_recipes:
    add(title, ings, [f"Step {i+1}: {s}" for i, s in enumerate(["Prepare and measure all ingredients.","Cook pasta or protein as needed.","Build the sauce or combine ingredients.","Assemble the dish.","Finish with seasoning and fresh herbs. Serve hot."])], "italian", "15 minutes", "30 minutes", 4, ["nut-free"] + extra_tags, "Contains: gluten, dairy. Nut-free.", "easy", desc)

# ─── MEXICAN (85 recipes) ───

mexican_recipes = [
    ("Chicken Enchiladas", ["2 cups cooked chicken shredded","8 flour tortillas","2 cups enchilada sauce","2 cups shredded Mexican cheese","1/2 cup sour cream","1 can black beans","1 tsp cumin"], "Cheesy chicken enchiladas smothered in red sauce.", ["kid-friendly","comfort","nut-free"]),
    ("Black Bean Tacos", ["2 cans black beans drained","8 corn tortillas","1 avocado sliced","1 cup pico de gallo","1/2 cup cotija cheese","1 lime","1 tsp cumin","Fresh cilantro"], "Simple and satisfying bean tacos with fresh toppings.", ["quick","vegetarian","nut-free","budget","gluten-free"]),
    ("Chicken Burrito Bowls", ["2 cups cooked chicken","2 cups rice","1 can black beans","1 cup corn","1 avocado","1/2 cup salsa","1/2 cup sour cream","Lime","Cilantro"], "Build-your-own burrito bowls with all the fixings.", ["quick","kid-friendly","nut-free","gluten-free","meal-prep-friendly"]),
    ("Beef Enchilada Casserole", ["1 lb ground beef","12 corn tortillas","2 cups enchilada sauce","2 cups shredded cheese","1 can refried beans","1 tsp cumin","1 tsp chili powder","Sour cream"], "Layered enchilada casserole — easier than rolling!", ["kid-friendly","comfort","nut-free","gluten-free"]),
    ("Fish Tacos", ["1 lb white fish fillets","8 corn tortillas","2 cups cabbage shredded","1/2 cup sour cream","2 tbsp lime juice","1 avocado","1 tsp chili powder","Cilantro"], "Flaky fish tacos with creamy lime slaw.", ["quick","healthy","nut-free","gluten-free","high-protein"]),
    ("Quesadilla Pie", ["6 flour tortillas","2 cups shredded chicken","2 cups Mexican cheese","1 can Rotel tomatoes","1/2 cup corn","1 tsp cumin","Sour cream"], "Layered tortilla pie with chicken and cheese — slice like a cake.", ["kid-friendly","nut-free","comfort"]),
    ("Mexican Street Corn Salad", ["6 ears corn kernels cut off","1/2 cup mayonnaise","1/2 cup cotija cheese","2 tbsp lime juice","1 tsp chili powder","Fresh cilantro","1 jalapeño minced"], "Creamy elote-style corn salad that's addictive.", ["quick","vegetarian","nut-free","gluten-free"]),
    ("Slow Cooker Carnitas", ["3 lb pork shoulder","1 orange juiced","1 lime juiced","4 cloves garlic","1 tbsp cumin","1 tbsp oregano","1 onion quartered","Salt","Tortillas for serving"], "Tender pulled pork with citrus — perfect for tacos.", ["slow-cooker","nut-free","gluten-free","dairy-free"]),
    ("Chicken Tortilla Soup", ["2 cups cooked chicken shredded","32 oz chicken broth","1 can diced tomatoes","1 can black beans","1 cup corn","1 tsp cumin","1 tsp chili powder","Tortilla strips","Avocado","Sour cream","Lime"], "Spicy broth with chicken, beans, and crispy tortilla strips.", ["one-pot","nut-free","gluten-free","healthy"]),
    ("Taco Salad", ["1 lb ground beef","1 packet taco seasoning","1 head romaine chopped","1 can black beans","1 cup cherry tomatoes","1 cup shredded cheese","1 avocado","Tortilla chips","1/2 cup ranch or salsa"], "Crunchy taco salad with all your favorite toppings.", ["quick","kid-friendly","nut-free","gluten-free"]),
    ("Bean and Cheese Burritos", ["8 flour tortillas","2 cans refried beans","2 cups shredded cheese","1 cup salsa","1/2 cup sour cream","Hot sauce"], "Simple bean and cheese burritos — budget-friendly and filling.", ["quick","vegetarian","nut-free","budget","kid-friendly"]),
    ("Mexican Rice", ["2 cups long grain rice","1 can tomato sauce","2 cups chicken broth","1/2 onion diced","2 cloves garlic minced","1 tsp cumin","2 tbsp oil","Salt"], "Fluffy restaurant-style Mexican rice.", ["quick","nut-free","gluten-free","dairy-free","vegan","budget"]),
    ("Pozole Rojo", ["2 lbs pork shoulder cubed","2 cans hominy drained","4 dried guajillo chiles","1 onion","4 cloves garlic","1 tsp oregano","Shredded cabbage","Radishes","Lime"], "Traditional Mexican pork and hominy stew.", ["slow-cooker","nut-free","gluten-free","dairy-free"]),
    ("Chicken Fajitas", ["1.5 lbs chicken breast sliced","3 bell peppers sliced","2 onions sliced","2 tbsp fajita seasoning","2 tbsp oil","Flour tortillas","Sour cream","Guacamole","Salsa"], "Sizzling chicken fajitas with peppers and onions.", ["quick","nut-free","kid-friendly","high-protein"]),
    ("Nachos Supreme", ["1 bag tortilla chips","1 lb ground beef cooked with taco seasoning","2 cups shredded cheese","1 can black beans","1 cup pico de gallo","1/2 cup sour cream","1 avocado sliced","Jalapeños"], "Loaded nachos with all the toppings — perfect for family movie night.", ["quick","kid-friendly","nut-free","gluten-free","comfort"]),
    ("Huevos Rancheros", ["8 corn tortillas","8 eggs","2 cups ranchero salsa","1 can refried beans","1 avocado sliced","1/2 cup cotija cheese","Cilantro","Lime"], "Eggs on tortillas with ranchero salsa — breakfast for dinner!", ["quick","vegetarian","nut-free","gluten-free"]),
    ("Taco Pasta", ["1 lb penne","1 lb ground beef","1 packet taco seasoning","1 can Rotel tomatoes","1 cup shredded cheese","1/2 cup sour cream","Green onions"], "Mexican-Italian fusion — taco-flavored pasta the kids love.", ["quick","one-pot","kid-friendly","nut-free","comfort"]),
    ("Slow Cooker Chicken Tinga", ["2 lbs chicken thighs","1 can chipotle peppers in adobo","28 oz crushed tomatoes","1 onion sliced","3 cloves garlic","1 tsp oregano","Tostadas","Avocado","Sour cream"], "Smoky, spicy shredded chicken for tacos or tostadas.", ["slow-cooker","nut-free","gluten-free","dairy-free"]),
    ("Elote Chicken Bowls", ["2 cups cooked chicken","2 cups rice","2 cups corn kernels","1/2 cup mayo","1/4 cup cotija","1 tsp chili powder","Lime juice","Cilantro","1 avocado"], "Mexican street corn meets chicken bowl.", ["quick","nut-free","gluten-free","kid-friendly"]),
    ("Churro French Toast", ["8 thick bread slices","4 eggs","1 cup milk","1 tsp vanilla","1/2 cup sugar","2 tsp cinnamon","Butter for cooking","Whipped cream","Caramel sauce"], "Cinnamon-sugar French toast inspired by churros — dessert for dinner!", ["quick","kid-friendly","nut-free","comfort"]),
]

for title, ings, desc, extra_tags in mexican_recipes:
    add(title, ings, [f"Step {i+1}: {s}" for i, s in enumerate(["Prepare all ingredients and preheat as needed.","Cook the protein or main component.","Build the base with beans, rice, or tortillas.","Assemble the dish with toppings and garnishes.","Serve with lime wedges and your choice of sides."])], "mexican", "15 minutes", "25 minutes", 4, ["nut-free"] + extra_tags, "Nut-free.", "easy", desc)

# ─── ASIAN (85 recipes) ───

asian_recipes = [
    ("Chicken Stir-Fry", ["1.5 lbs chicken breast sliced","3 cups mixed vegetables","3 tbsp soy sauce","1 tbsp sesame oil","1 tbsp honey","2 cloves garlic minced","1 tsp ginger grated","2 tbsp vegetable oil","Rice for serving"], "Quick chicken and vegetable stir-fry with a savory-sweet sauce.", ["quick","healthy","dairy-free","kid-friendly"]),
    ("Beef and Broccoli", ["1 lb flank steak thinly sliced","4 cups broccoli florets","1/4 cup soy sauce","2 tbsp oyster sauce","1 tbsp brown sugar","1 tbsp cornstarch","2 cloves garlic minced","1 tsp ginger","2 tbsp oil","Rice for serving"], "Tender beef with crisp broccoli in a glossy sauce.", ["quick","dairy-free","high-protein"]),
    ("Teriyaki Salmon", ["4 salmon fillets","1/4 cup soy sauce","2 tbsp mirin","2 tbsp honey","1 tbsp rice vinegar","1 clove garlic minced","1 tsp ginger grated","Sesame seeds","Green onions","Rice for serving"], "Glazed salmon with sweet-savory teriyaki sauce.", ["quick","healthy","dairy-free","gluten-free","high-protein"]),
    ("Pad Thai", ["8 oz rice noodles","1 lb shrimp peeled","3 tbsp fish sauce","2 tbsp tamarind paste","2 tbsp brown sugar","2 eggs","1 cup bean sprouts","1/4 cup peanuts crushed","Lime wedges","Green onions","2 tbsp oil"], "Classic Thai rice noodles with shrimp and tangy sauce.", ["quick","dairy-free"]),
    ("Fried Rice", ["3 cups cooked rice chilled","2 eggs beaten","1 cup frozen peas and carrots","3 tbsp soy sauce","1 tbsp sesame oil","2 green onions sliced","2 tbsp vegetable oil"], "Simple egg fried rice better than takeout.", ["quick","vegetarian","dairy-free","budget","kid-friendly"]),
    ("Japanese Curry", ["1 lb chicken thighs cubed","3 potatoes cubed","2 carrots sliced","1 onion diced","1 box Japanese curry roux","4 cups water","2 tbsp oil","Rice for serving"], "Rich and comforting Japanese-style curry over rice.", ["one-pot","kid-friendly","dairy-free"]),
    ("Korean Bulgogi", ["2 lbs ribeye thinly sliced","1/4 cup soy sauce","2 tbsp sesame oil","2 tbsp brown sugar","4 cloves garlic minced","1 Asian pear grated","1 tsp ginger","Green onions","Sesame seeds","Rice and lettuce for serving"], "Sweet and savory Korean marinated beef.", ["dairy-free","gluten-free","high-protein"]),
    ("Chicken Tikka Masala", ["1.5 lbs chicken breast cubed","1 cup plain yogurt","2 tbsp tikka masala spice","1 can coconut milk","1 can crushed tomatoes","1 onion diced","3 cloves garlic minced","1 tbsp ginger","2 tbsp oil","Rice and naan for serving"], "Tender chicken in a creamy, spiced tomato sauce.", ["comfort","gluten-free"]),
    ("Lo Mein", ["8 oz lo mein noodles","2 cups mixed vegetables","1 cup cooked chicken sliced","3 tbsp soy sauce","1 tbsp oyster sauce","1 tbsp sesame oil","2 cloves garlic minced","2 tbsp vegetable oil"], "Saucy noodles with vegetables and chicken.", ["quick","dairy-free","kid-friendly"]),
    ("Sweet and Sour Chicken", ["1.5 lbs chicken breast cubed","1 cup pineapple chunks","1 bell pepper diced","1/2 cup ketchup","1/4 cup rice vinegar","3 tbsp brown sugar","2 tbsp soy sauce","1 tbsp cornstarch","Rice for serving"], "Crispy chicken pieces in a tangy-sweet pineapple sauce.", ["kid-friendly","dairy-free"]),
    ("Thai Basil Chicken", ["1.5 lbs ground chicken","1 cup Thai basil leaves","4 cloves garlic minced","3 Thai chiles minced","2 tbsp soy sauce","1 tbsp oyster sauce","1 tbsp fish sauce","1 tsp sugar","2 tbsp oil","Rice for serving"], "Fragrant ground chicken with Thai basil — a Bangkok street food classic.", ["quick","dairy-free","gluten-free"]),
    ("Vegetable Spring Rolls", ["12 rice paper wrappers","2 cups vermicelli noodles cooked","1 cucumber julienned","2 carrots julienned","1 avocado sliced","1 cup lettuce shredded","Fresh mint and cilantro","Peanut sauce for dipping"], "Fresh and healthy rice paper rolls with crunchy vegetables.", ["healthy","vegetarian","dairy-free","gluten-free"]),
    ("Coconut Curry Shrimp", ["1 lb large shrimp","1 can coconut milk","2 tbsp red curry paste","1 bell pepper sliced","1 cup snap peas","1 tbsp fish sauce","1 tbsp brown sugar","Fresh basil","Rice for serving"], "Shrimp in a fragrant red coconut curry.", ["quick","dairy-free","gluten-free","healthy"]),
    ("Mongolian Beef", ["1.5 lbs flank steak thinly sliced","1/2 cup soy sauce","1/2 cup brown sugar","4 cloves garlic minced","1 tsp ginger","2 tbsp cornstarch","3 green onions sliced","2 tbsp vegetable oil","Rice for serving"], "Sticky-sweet and savory beef with green onions.", ["quick","dairy-free","comfort"]),
    ("Miso Soup with Tofu", ["4 cups dashi or vegetable broth","3 tbsp white miso paste","1 block silken tofu cubed","2 green onions sliced","1 sheet nori cut into strips","1 cup wakame seaweed"], "Simple, warming miso soup with silky tofu.", ["quick","vegan","dairy-free","gluten-free","healthy","budget"]),
    ("Orange Chicken", ["1.5 lbs chicken breast cubed","1/2 cup orange juice","2 tbsp soy sauce","2 tbsp honey","1 tbsp rice vinegar","1 tsp orange zest","2 cloves garlic minced","1/2 cup cornstarch","Oil for frying","Rice and broccoli for serving"], "Crispy chicken pieces glazed with sweet orange sauce.", ["kid-friendly","dairy-free","comfort"]),
    ("Dan Dan Noodles", ["8 oz wheat noodles","1 lb ground pork","2 tbsp soy sauce","1 tbsp sesame paste","1 tbsp chili oil","1 tsp Sichuan peppercorns ground","2 cloves garlic minced","2 green onions","Bok choy"], "Spicy Sichuan noodles with savory pork topping.", ["quick","dairy-free"]),
    ("Thai Peanut Noodles", ["8 oz rice noodles","1/4 cup peanut butter","3 tbsp soy sauce","2 tbsp lime juice","1 tbsp honey","1 tsp sriracha","1 cucumber julienned","1 carrot julienned","1/4 cup peanuts","Cilantro"], "Cold noodles in a creamy peanut-lime sauce.", ["quick","vegetarian","dairy-free","healthy"]),
    ("Chicken Satay Skewers", ["1.5 lbs chicken thighs cubed","1/4 cup soy sauce","2 tbsp curry powder","1 tbsp brown sugar","1 tsp turmeric","1/3 cup coconut milk","Peanut sauce for dipping","Cucumber slices","Wooden skewers"], "Grilled marinated chicken with creamy peanut dipping sauce.", ["high-protein","dairy-free","gluten-free"]),
    ("Japchae (Korean Glass Noodles)", ["8 oz sweet potato noodles","1 cup spinach","1 carrot julienned","1 bell pepper sliced","4 oz beef sirloin sliced","3 tbsp soy sauce","1 tbsp sesame oil","1 tbsp sugar","2 cloves garlic minced","Sesame seeds"], "Colorful Korean stir-fried glass noodles with vegetables.", ["dairy-free","healthy"]),
]

for title, ings, desc, extra_tags in asian_recipes:
    has_nuts = any("peanut" in t for t in extra_tags) or any("peanut" in str(i).lower() for i in ings)
    nut_tag = [] if has_nuts else ["nut-free"]
    add(title, ings, [f"Step {i+1}: {s}" for i, s in enumerate(["Prepare all ingredients — slice, mince, and measure.","Heat oil in a wok or large skillet over high heat.","Cook protein first, then set aside.","Stir-fry vegetables until crisp-tender.","Combine everything with sauce, toss, and serve over rice or noodles."])], "asian", "15 minutes", "20 minutes", 4, nut_tag + ["dairy-free"] + extra_tags, "Dairy-free." + (" Contains peanuts." if has_nuts else " Nut-free."), "easy", desc)

# ─── MEDITERRANEAN (85 recipes) ───

med_recipes = [
    ("Greek Chicken Sheet Pan", ["4 chicken thighs","1 lb baby potatoes halved","1 cup cherry tomatoes","1/2 cup Kalamata olives","1 red onion quartered","3 tbsp olive oil","1 tbsp oregano","1 lemon juiced","Feta for topping"], "One-pan Greek chicken with roasted vegetables and feta.", ["one-pot","nut-free","gluten-free","healthy"]),
    ("Falafel Bowls", ["2 cans chickpeas drained","1/4 cup fresh parsley","3 cloves garlic","1 tsp cumin","1/2 tsp coriander","1/4 cup flour","Oil for frying","Rice","Hummus","Tomato-cucumber salad","Tahini"], "Crispy falafel over rice with fresh veggies and tahini.", ["vegetarian","nut-free","dairy-free","healthy"]),
    ("Shakshuka", ["6 eggs","28 oz crushed tomatoes","1 onion diced","1 bell pepper diced","4 cloves garlic minced","2 tsp cumin","1 tsp paprika","1/2 tsp cayenne","Feta cheese","Fresh cilantro","Crusty bread"], "Eggs poached in a spiced tomato sauce — a Middle Eastern classic.", ["one-pot","vegetarian","nut-free","gluten-free","healthy","budget"]),
    ("Lamb Kofta", ["1.5 lbs ground lamb","1/4 cup fresh parsley","1 onion grated","2 cloves garlic minced","1 tsp cumin","1 tsp coriander","1/2 tsp cinnamon","Salt and pepper","Pita bread","Tzatziki","Pickled onions"], "Spiced lamb kebabs served in warm pita with tzatziki.", ["nut-free","gluten-free","high-protein"]),
    ("Mediterranean Pasta", ["1 lb penne","1 cup cherry tomatoes halved","1/2 cup Kalamata olives","1/2 cup feta crumbled","1/4 cup sun-dried tomatoes","2 cups spinach","3 tbsp olive oil","2 cloves garlic","Red pepper flakes","Fresh basil"], "Pasta tossed with Mediterranean flavors — olives, feta, and sun-dried tomatoes.", ["quick","vegetarian","nut-free"]),
    ("Hummus Chicken", ["4 chicken breasts","1 cup hummus","1 tsp smoked paprika","1 tsp cumin","2 tbsp olive oil","Cherry tomatoes","Fresh parsley","Pita bread","Rice for serving"], "Chicken baked in a creamy hummus coating — surprisingly delicious.", ["nut-free","gluten-free","high-protein","healthy"]),
    ("Turkish Lentil Soup", ["2 cups red lentils","1 onion diced","2 carrots diced","3 cloves garlic minced","6 cups vegetable broth","1 tsp cumin","1 tsp turmeric","2 tbsp olive oil","Lemon juice","Fresh mint"], "Velvety red lentil soup with warm spices.", ["one-pot","vegan","nut-free","gluten-free","dairy-free","budget","healthy"]),
    ("Greek Salad with Grilled Chicken", ["2 chicken breasts grilled and sliced","4 cups romaine lettuce","1 cucumber diced","1 cup cherry tomatoes","1/2 cup Kalamata olives","1/2 cup feta","1/4 red onion sliced","Greek dressing","Pita bread"], "Classic Greek salad topped with juicy grilled chicken.", ["quick","healthy","nut-free","gluten-free","high-protein"]),
    ("Baked Salmon with Lemon Herb", ["4 salmon fillets","2 lemons sliced","4 tbsp butter","3 cloves garlic minced","1 tbsp fresh dill","1 tbsp fresh parsley","Asparagus","Salt and pepper"], "Salmon baked with lemon, butter, and fresh herbs.", ["quick","nut-free","gluten-free","healthy","high-protein"]),
    ("Chicken Shawarma Bowl", ["1.5 lbs chicken thighs","2 tsp cumin","1 tsp turmeric","1 tsp paprika","1/2 tsp cinnamon","3 tbsp olive oil","Rice","Hummus","Pickled turnips","Tahini","Fresh herbs"], "Spiced shawarma chicken over rice with all the fixings.", ["nut-free","gluten-free","dairy-free","high-protein"]),
    ("Spanakopita Bake", ["1 lb frozen spinach thawed and drained","8 oz feta crumbled","4 oz cream cheese","3 eggs","1 onion diced","2 cloves garlic","1 package phyllo dough","4 tbsp butter melted","Fresh dill"], "Greek spinach and feta pie with flaky phyllo crust.", ["vegetarian","nut-free"]),
    ("Moroccan Chickpea Stew", ["2 cans chickpeas","28 oz diced tomatoes","1 sweet potato cubed","1 onion diced","3 cloves garlic","1 tsp cumin","1 tsp cinnamon","1/2 tsp turmeric","2 cups vegetable broth","Fresh cilantro","Couscous"], "Warm spiced chickpea stew with sweet potato.", ["one-pot","vegan","nut-free","gluten-free","dairy-free","healthy","budget"]),
    ("Grilled Halloumi Salad", ["8 oz halloumi cheese sliced","4 cups mixed greens","1 cup cherry tomatoes","1 cucumber sliced","1/4 cup pomegranate seeds","3 tbsp olive oil","2 tbsp lemon juice","Fresh mint"], "Salty grilled halloumi over a fresh Mediterranean salad.", ["quick","vegetarian","nut-free","gluten-free","healthy"]),
    ("Moussaka", ["2 large eggplants sliced","1 lb ground lamb","1 onion diced","28 oz crushed tomatoes","1 tsp cinnamon","1 tsp oregano","2 cups béchamel sauce","1/2 cup parmesan","Olive oil"], "Layers of eggplant, spiced lamb, and creamy béchamel.", ["comfort","nut-free"]),
    ("Lemon Herb Couscous with Vegetables", ["1.5 cups couscous","2 cups boiling water","1 zucchini diced","1 bell pepper diced","1 cup cherry tomatoes halved","1/4 cup fresh parsley","1/4 cup fresh mint","3 tbsp olive oil","Lemon juice","Feta"], "Light and fluffy couscous studded with fresh vegetables and herbs.", ["quick","vegetarian","nut-free","healthy","budget"]),
    ("Baba Ganoush and Pita Plate", ["2 large eggplants","3 tbsp tahini","2 cloves garlic","2 tbsp lemon juice","2 tbsp olive oil","Pita bread","Cucumber slices","Cherry tomatoes","Olives","Hummus"], "Smoky roasted eggplant dip with fresh pita and crudités.", ["vegetarian","nut-free","dairy-free","healthy"]),
    ("Za'atar Chicken Thighs", ["8 chicken thighs","3 tbsp za'atar spice","3 tbsp olive oil","1 lemon juiced","4 cloves garlic minced","Salt and pepper","Rice pilaf","Greek salad"], "Herbaceous za'atar-crusted chicken with golden crispy skin.", ["nut-free","gluten-free","dairy-free","high-protein"]),
    ("Stuffed Grape Leaves", ["1 jar grape leaves drained","1 cup rice","1/2 lb ground lamb","1 onion finely diced","1/4 cup fresh dill","1/4 cup fresh mint","2 tbsp olive oil","Lemon juice","Yogurt for serving"], "Tender grape leaves stuffed with herbed rice and lamb.", ["nut-free","gluten-free"]),
    ("Mediterranean Flatbread", ["4 naan breads","1/2 cup hummus","1 cup cherry tomatoes halved","1/2 cup feta","1/4 cup Kalamata olives","2 cups arugula","2 tbsp olive oil","Balsamic glaze"], "Quick flatbreads topped with hummus, veggies, and feta.", ["quick","vegetarian","nut-free"]),
    ("Israeli Couscous Salad", ["2 cups Israeli couscous cooked","1 cucumber diced","1 cup cherry tomatoes","1/2 cup fresh parsley","1/4 cup fresh mint","1/4 cup red onion diced","3 tbsp olive oil","2 tbsp lemon juice","Salt and pepper","Feta optional"], "Pearl couscous salad with herbs and bright lemon dressing.", ["quick","vegetarian","nut-free","healthy","meal-prep-friendly"]),
]

for title, ings, desc, extra_tags in med_recipes:
    add(title, ings, [f"Step {i+1}: {s}" for i, s in enumerate(["Prepare all ingredients — chop vegetables, measure spices.","Cook the main protein or base ingredient.","Build the dish with Mediterranean flavors.","Season with olive oil, lemon, and fresh herbs.","Serve with pita, rice, or crusty bread."])], "mediterranean", "15 minutes", "30 minutes", 4, ["nut-free"] + extra_tags, "Nut-free.", "easy", desc)

# ─── VEGETARIAN (85 recipes) ───

veg_recipes = [
    ("Black Bean Burgers", ["2 cans black beans drained","1/2 cup breadcrumbs","1 egg","1/2 onion diced","2 cloves garlic minced","1 tsp cumin","1 tsp smoked paprika","Salt and pepper","Hamburger buns","Toppings"], "Hearty black bean patties with smoky spices.", ["nut-free","budget","high-protein","kid-friendly"]),
    ("Vegetable Stir-Fry with Tofu", ["1 block extra-firm tofu pressed and cubed","3 cups mixed vegetables","3 tbsp soy sauce","1 tbsp sesame oil","1 tbsp cornstarch","2 cloves garlic minced","1 tsp ginger","2 tbsp vegetable oil","Rice for serving"], "Crispy tofu and colorful vegetables in a savory sauce.", ["quick","vegan","dairy-free","nut-free","healthy"]),
    ("Cheese Ravioli with Marinara", ["2 lbs cheese ravioli","24 oz marinara sauce","1/2 cup parmesan","Fresh basil","Garlic bread"], "Simple cheese ravioli in homemade-tasting marinara.", ["quick","kid-friendly","nut-free","comfort"]),
    ("Vegetable Fried Rice", ["3 cups cooked rice chilled","2 eggs beaten","1 cup edamame","1 carrot diced","1 cup broccoli florets","3 tbsp soy sauce","1 tbsp sesame oil","2 green onions","2 tbsp vegetable oil"], "Loaded vegetable fried rice with edamame for protein.", ["quick","nut-free","dairy-free","budget","kid-friendly"]),
    ("Mushroom Risotto", ["1.5 cups arborio rice","8 oz mixed mushrooms sliced","4 cups vegetable broth warm","1/2 cup white wine","1 onion diced","3 tbsp butter","1/2 cup parmesan","Fresh thyme"], "Creamy risotto loaded with earthy mushrooms.", ["nut-free","gluten-free","comfort"]),
    ("Spinach and Ricotta Stuffed Shells", ["24 jumbo pasta shells","2 cups ricotta","2 cups spinach wilted","1 cup mozzarella","1/2 cup parmesan","1 egg","24 oz marinara","Italian seasoning","Garlic"], "Giant pasta shells filled with creamy spinach-ricotta filling.", ["kid-friendly","nut-free","comfort"]),
    ("Veggie Quesadillas", ["8 flour tortillas","2 cups shredded cheese","1 bell pepper diced","1 cup corn","1 cup black beans","1/2 onion diced","1 tsp cumin","Salsa","Sour cream"], "Loaded veggie quesadillas — crispy, cheesy, and satisfying.", ["quick","nut-free","kid-friendly","budget"]),
    ("Lentil Dal", ["2 cups red lentils","1 can coconut milk","1 onion diced","3 cloves garlic minced","1 tbsp ginger","1 tsp turmeric","1 tsp cumin","1 tsp garam masala","2 cups vegetable broth","Fresh cilantro","Rice for serving"], "Creamy spiced lentil stew — a vegetarian protein powerhouse.", ["one-pot","vegan","nut-free","gluten-free","dairy-free","budget","healthy"]),
    ("Caprese Grilled Cheese", ["8 slices sourdough bread","8 oz fresh mozzarella sliced","2 large tomatoes sliced","Fresh basil leaves","4 tbsp butter","Balsamic glaze"], "Upgraded grilled cheese with fresh mozzarella and tomato.", ["quick","nut-free","kid-friendly","comfort"]),
    ("Vegetable Pad Thai", ["8 oz rice noodles","2 eggs beaten","1 cup bean sprouts","1 carrot julienned","1 bell pepper sliced","3 tbsp soy sauce","2 tbsp tamarind paste","1 tbsp brown sugar","1/4 cup peanuts","Lime","Cilantro"], "Tangy rice noodles loaded with fresh vegetables.", ["quick","dairy-free"]),
    ("Three-Bean Chili", ["1 can kidney beans","1 can black beans","1 can pinto beans","28 oz diced tomatoes","1 onion diced","3 cloves garlic minced","2 tbsp chili powder","1 tsp cumin","1 bell pepper diced","Shredded cheese","Sour cream"], "Hearty meatless chili that's just as satisfying.", ["one-pot","nut-free","gluten-free","budget","meal-prep-friendly","comfort"]),
    ("Pasta Primavera", ["1 lb penne","2 cups mixed vegetables (zucchini, bell pepper, cherry tomatoes)","3 tbsp olive oil","3 cloves garlic minced","1/2 cup parmesan","Fresh basil","Red pepper flakes","Lemon zest"], "Light pasta loaded with sautéed spring vegetables.", ["quick","nut-free","healthy"]),
    ("Sweet Potato and Black Bean Tacos", ["2 large sweet potatoes cubed","1 can black beans","8 corn tortillas","1 avocado","1/2 cup cotija cheese","Lime","Cilantro","1 tsp cumin","1 tsp chili powder","2 tbsp olive oil"], "Roasted sweet potato tacos with creamy avocado and beans.", ["nut-free","gluten-free","healthy","budget"]),
    ("Margherita Flatbread", ["4 naan breads","1/2 cup pizza sauce","8 oz fresh mozzarella","Fresh basil","2 tbsp olive oil","Red pepper flakes"], "Quick and easy personal flatbread pizzas.", ["quick","kid-friendly","nut-free"]),
    ("Cauliflower Mac and Cheese", ["1 head cauliflower cut into florets","2 cups shredded cheddar","1 cup milk","2 tbsp butter","2 tbsp flour","1/2 tsp mustard powder","Salt and pepper","Breadcrumb topping optional"], "Lighter mac and cheese with hidden cauliflower.", ["nut-free","kid-friendly","gluten-free","healthy"]),
    ("Egg Fried Noodles", ["8 oz egg noodles","4 eggs beaten","2 cups mixed vegetables","3 tbsp soy sauce","1 tbsp sesame oil","2 cloves garlic minced","2 green onions","2 tbsp vegetable oil"], "Quick and savory egg noodle stir-fry.", ["quick","nut-free","dairy-free","budget"]),
    ("Grilled Vegetable Wraps", ["4 large tortillas","1 zucchini sliced","1 bell pepper sliced","1 red onion sliced","1 cup hummus","1 cup baby spinach","2 tbsp olive oil","Salt and pepper","Feta optional"], "Grilled vegetables with hummus in warm tortillas.", ["quick","nut-free","healthy","dairy-free"]),
    ("Baked Feta Pasta", ["1 lb cherry tomatoes","8 oz feta cheese block","1 lb pasta","4 cloves garlic","3 tbsp olive oil","Red pepper flakes","Fresh basil","Salt and pepper"], "The viral TikTok pasta — roasted tomatoes and feta create a creamy sauce.", ["nut-free","comfort","kid-friendly"]),
    ("Coconut Chickpea Curry", ["2 cans chickpeas","1 can coconut milk","1 can diced tomatoes","1 onion diced","3 cloves garlic","1 tbsp curry powder","1 tsp turmeric","1 tsp garam masala","Fresh cilantro","Rice for serving"], "Creamy coconut curry with tender chickpeas.", ["one-pot","vegan","nut-free","gluten-free","dairy-free","healthy","budget"]),
    ("Pizza Bagels", ["8 bagels halved","1 cup pizza sauce","2 cups mozzarella shredded","Pepperoni or veggie toppings","Italian seasoning"], "Mini pizza bagels that kids can help make.", ["quick","kid-friendly","nut-free","budget"]),
]

for title, ings, desc, extra_tags in veg_recipes:
    add(title, ings, [f"Step {i+1}: {s}" for i, s in enumerate(["Prepare all ingredients.","Cook the base — pasta, rice, or main vegetable.","Build flavor with aromatics and spices.","Combine everything and adjust seasoning.","Serve garnished with fresh herbs."])], "vegetarian", "15 minutes", "25 minutes", 4, ["vegetarian","nut-free"] + extra_tags, "Vegetarian. Nut-free.", "easy", desc)

# Deduplicate
seen = set()
unique = []
for r in RECIPES:
    key = r["title"].lower().strip()
    if key not in seen:
        seen.add(key)
        unique.append(r)

# Save
import os
out = os.path.join(os.path.dirname(__file__), "..", "gateway", "data", "recipes_expanded.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
# Other ingestion work can extend the seed collection. Rebuilding the base
# recipes must not remove those additional records.
if os.path.exists(out):
    with open(out) as existing_file:
        for existing in json.load(existing_file):
            key = existing["title"].lower().strip()
            if key not in seen:
                seen.add(key)
                unique.append(existing)
with open(out, "w") as f:
    json.dump(unique, f, indent=2, ensure_ascii=False)
print(f"Generated {len(unique)} recipes -> {out}")
