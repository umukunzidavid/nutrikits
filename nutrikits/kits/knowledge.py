"""Starter nutrition knowledge for the Learn section.

This is general, widely accepted food information written in plain language. It is a DRAFT:
have it reviewed by a qualified dietitian or nutritionist (fill in "Reviewed by" in the Django admin
once they have) before relying on it. Never state numbers here that you have not checked.
"""

# name, kinyarwanda, kind, emoji, linked ingredient, summary, nutrients, benefits, cautions, tips
FOODS = [
    # ---------------------------------------------------------------- fruits
    ("Avocado", "Avoka", "fruit", "🥑", "Avocado",
     "A creamy fruit rich in unsaturated fats, fibre and potassium.",
     "Healthy fats, fibre, potassium, folate, vitamin E",
     ["Mostly unsaturated fat, the kind that supports heart health when it replaces butter or fried foods", "Fibre helps you feel full and supports digestion", "Folate is important in pregnancy"],
     ["Energy-dense: half an avocado is a good portion, not a whole one at every meal", "Rich in potassium. People with kidney disease who were told to limit potassium should ask their doctor first"],
     ["Ripe when it gives slightly to a gentle squeeze", "Add to beans, eggs or salad instead of butter or mayonnaise"]),
    ("Banana (ripe)", "Igitoki cyeze", "fruit", "🍌", "Banana (ripe)",
     "A quick, filling fruit that supplies energy and potassium.",
     "Carbohydrate, potassium, vitamin B6, vitamin C, fibre",
     ["Easy snack that gives steady energy", "Potassium supports normal blood pressure as part of a varied diet", "Soft and easy to eat for children and older people"],
     ["Contains natural sugar. People with diabetes should watch portion size and ask their clinic how much suits them", "People told to limit potassium (some kidney conditions) should check with their doctor"],
     ["Pair with groundnuts or yoghurt to keep you full longer", "Very ripe bananas are sweeter, so use fewer in porridge"]),
    ("Mango", "Umwembe", "fruit", "🥭", None,
     "A sweet seasonal fruit full of vitamin C and carotenoids.",
     "Vitamin C, vitamin A (carotenoids), fibre",
     ["Vitamin C helps the body absorb iron from beans and greens", "Carotenoids are turned into vitamin A, which supports eyes and the immune system"],
     ["Naturally sweet. Keep to a modest portion if you have diabetes", "Wash the skin well before cutting. Some people react to the skin or sap"],
     ["Eat the fruit whole instead of drinking it as juice, so you keep the fibre"]),
    ("Passion fruit", "Marakuja", "fruit", "🟣", "Passion fruit",
     "Tart, aromatic fruit with a lot of fibre in its seeds.",
     "Vitamin C, vitamin A, fibre, small amounts of iron and potassium",
     ["Seeds and pulp give fibre", "Vitamin C helps iron absorption"],
     ["Fruit juice drinks sold in shops are often heavily sweetened. Check the label", "Rarely, people with a latex allergy also react to passion fruit"],
     ["Spoon the pulp over porridge or yoghurt", "If you make juice at home, add little or no sugar"]),
    ("Pineapple", "Inanasi", "fruit", "🍍", None,
     "A juicy tropical fruit high in vitamin C.",
     "Vitamin C, manganese, fibre, bromelain",
     ["Vitamin C supports the immune system and iron absorption", "Refreshing, and a good way to add fruit to the day"],
     ["Its acid can sting the mouth or worsen heartburn for some people", "Contains natural sugar, so keep portions moderate with diabetes"],
     ["Choose fruit that smells sweet at the base", "Fresh fruit is a better choice than canned fruit in syrup"]),
    ("Papaya", "Pawpaw", "fruit", "🍈", None,
     "A soft, sweet fruit that is high in vitamin C and carotenoids.",
     "Vitamin C, vitamin A (carotenoids), folate, fibre",
     ["Rich in vitamin C", "Gentle on the stomach and easy for young children to eat"],
     ["Unripe or half-ripe papaya is usually advised against during pregnancy. Ripe papaya is generally considered fine. Ask your midwife or doctor", "Papaya sap can irritate skin and mouth"],
     ["Choose fruit that is mostly yellow-orange and soft"]),
    ("Orange", "Icunga", "fruit", "🍊", None,
     "A familiar citrus fruit that is an excellent source of vitamin C.",
     "Vitamin C, folate, fibre, potassium",
     ["Vitamin C helps the body absorb iron from plant foods", "Eating the whole fruit gives fibre as well"],
     ["Acidic: may bother people with reflux or mouth sores", "Juice has far less fibre than the fruit and is easy to over-drink"],
     ["Eat an orange with a bean meal to help iron absorption"]),

    # ---------------------------------------------------------------- vegetables
    ("Amaranth leaves", "Dodo", "vegetable", "🥬", "Amaranth leaves",
     "A traditional leafy green that is very nutrient-dense.",
     "Iron, calcium, vitamin A, vitamin C, vitamin K, folate, fibre",
     ["A good plant source of iron and calcium", "Folate and iron are especially useful in pregnancy and for preventing anaemia", "Cheap and widely available"],
     ["Contains oxalates. People who form kidney stones may be told to limit high-oxalate greens", "Leafy greens contain vitamin K. If you take warfarin, keep your intake steady and tell your clinic", "Wash very well; cook thoroughly"],
     ["Do not overcook: a short cook keeps more vitamin C", "Add a squeeze of lemon or a tomato to improve iron absorption"]),
    ("Cassava leaves", "Isombe", "vegetable", "🌿", "Cassava leaves",
     "Pounded leaves used for isombe, rich in protein, vitamins and minerals for a leaf.",
     "Vitamin A, vitamin C, iron, protein, fibre",
     ["One of the most nutritious traditional greens", "Provides iron, vitamin C and some protein"],
     ["Raw cassava leaves contain natural cyanide-forming compounds. They must be pounded and cooked for a long time, never eaten raw or lightly cooked", "Bitter varieties of cassava need extra care in preparation"],
     ["Cook until fully soft, with the lid off for part of the time", "Isombe is often made with palm oil or groundnut paste. Use small amounts of oil"]),
    ("Spinach", "Epinari", "vegetable", "🥬", "Spinach",
     "A tender leafy green rich in vitamins.",
     "Vitamin K, vitamin A, folate, iron, magnesium",
     ["Folate and iron support healthy blood", "Vitamin K supports blood clotting and bones"],
     ["High in oxalates, so people prone to kidney stones may need to limit it", "Warfarin users should keep leafy greens steady and tell their clinic"],
     ["Wilts in a minute or two. Do not overcook"]),
    ("Cabbage", "Amashu", "vegetable", "🥬", "Cabbage",
     "A cheap, long-lasting vegetable that is high in vitamin C and fibre.",
     "Vitamin C, vitamin K, fibre, folate",
     ["Good value, and stores well", "Fibre supports digestion"],
     ["Can cause gas or bloating in some people. Cooking and chewing well can help", "Contains vitamin K (see spinach note for warfarin)"],
     ["Shred raw into salads, or steam lightly"]),
    ("Carrot", "Karoti", "vegetable", "🥕", "Carrot",
     "A sweet root vegetable rich in carotenoids.",
     "Beta-carotene (vitamin A), fibre, potassium, vitamin K",
     ["Beta-carotene is turned into vitamin A, which supports vision and immunity", "Crunchy, easy snack for children"],
     ["Whole raw carrot pieces are a choking risk for very young children. Grate or cook them"],
     ["A little oil with carrots helps your body absorb the carotenoids"]),
    ("Tomato", "Inyanya", "vegetable", "🍅", "Tomato",
     "A staple that adds flavour, vitamin C and lycopene.",
     "Vitamin C, potassium, lycopene, vitamin K",
     ["Vitamin C helps iron absorption when eaten with beans or greens", "Adds flavour so you need less salt"],
     ["Acidic, so it can trigger heartburn in some people", "Canned or packaged tomato paste can be high in salt. Check the label"],
     ["Fresh, ripe tomatoes keep best out of direct sun"]),
    ("Eggplant", "Intoryi", "vegetable", "🍆", "Eggplant",
     "A soft vegetable that soaks up flavour.",
     "Fibre, potassium, manganese, antioxidants in the skin",
     ["Low in calories and a good source of fibre", "Fills out a meal cheaply"],
     ["Absorbs oil easily when fried. Grill, roast or stew it for a lighter dish"],
     ["Cook until soft; undercooked eggplant is bitter and spongy"]),
    ("Pumpkin", "Igihaza", "vegetable", "🎃", "Pumpkin",
     "A mild, sweet squash rich in carotenoids.",
     "Beta-carotene (vitamin A), fibre, potassium, vitamin C",
     ["Great source of vitamin A", "Soft and mild, so good for children and older people"],
     ["Carbohydrate-containing. People with diabetes should count it as part of their starch portion"],
     ["Pumpkin seeds, roasted without much salt, are a nutritious snack"]),
    ("Onion", "Igitunguru", "vegetable", "🧅", "Onion",
     "A flavour base for almost every dish.",
     "Vitamin C, fibre, plant compounds such as quercetin",
     ["Adds a lot of flavour for very little cost, which can help you use less salt"],
     ["Raw onion can upset some stomachs or cause heartburn", "Not a replacement for medicine"],
     ["Cook slowly until soft and golden for sweetness"]),
    ("Garlic", "Tungurusumu", "vegetable", "🧄", "Garlic",
     "A strong flavouring used in small amounts.",
     "Manganese, vitamin B6, vitamin C, sulphur compounds",
     ["Adds flavour so you can use less salt"],
     ["Large amounts or garlic supplements can thin the blood slightly. Tell your doctor if you take blood thinners or are about to have surgery", "Can cause heartburn for some"],
     ["Add near the end of cooking to avoid bitterness"]),

    # ---------------------------------------------------------------- grains and tubers
    ("Sweet potato", "Ibijumba", "grain", "🍠", "Sweet potato",
     "A filling root; the orange-fleshed kind is rich in vitamin A.",
     "Complex carbohydrate, fibre, beta-carotene (orange types), vitamin C, potassium",
     ["Orange-fleshed varieties give a lot of vitamin A, which helps protect children's health", "Fibre and slow-release carbohydrate keep you full"],
     ["Still a starchy food. If you have diabetes, keep to your portion plan and ask your clinic", "Boiling or steaming keeps it lighter than frying"],
     ["Eat with beans or greens for a balanced meal", "Keep the skin on when it is clean, for extra fibre"]),
    ("Irish potato", "Ibirayi", "grain", "🥔", "Irish potato",
     "A common starchy staple, filling and cheap.",
     "Carbohydrate, potassium, vitamin C, vitamin B6",
     ["A good source of energy", "Contains potassium and vitamin C when cooked with the skin on"],
     ["Do not eat potatoes that are green or sprouting heavily: they can contain a natural toxin. Cut away small sprouts and discard green parts", "Chips and deep-fried potato add a lot of fat and salt"],
     ["Boil or bake instead of frying, and serve with vegetables"]),
    ("Maize flour", "Ifu y'ibigori", "grain", "🌽", "Maize flour",
     "The base of ugali / ubugari and porridge.",
     "Carbohydrate, some fibre, B vitamins (less in finely milled flour)",
     ["Gives energy at low cost", "Whole-grain maize flour has more fibre than very refined flour"],
     ["Maize and groundnuts stored in damp conditions can grow mould that makes aflatoxins. Never eat mouldy grain, and store it dry", "A plate of only maize lacks protein and vitamins. Add beans and vegetables"],
     ["Store in a dry, clean, covered container"]),
    ("Sorghum flour", "Ifu y'amasaka", "grain", "🌾", "Sorghum flour",
     "A traditional grain that is naturally gluten-free.",
     "Carbohydrate, fibre, iron, B vitamins, plant antioxidants",
     ["Good source of fibre and some iron", "Naturally gluten-free, which suits people with coeliac disease"],
     ["Store dry and clean to avoid mould", "Fermented sorghum drinks can contain alcohol. This is not suitable in pregnancy or for children"],
     ["Porridge with milk or groundnut paste makes a more complete breakfast"]),
    ("Green banana (matoke)", "Igitoki", "grain", "🍌", "Green banana (matoke)",
     "Cooking bananas, a staple starch in much of Rwanda.",
     "Carbohydrate, potassium, vitamin B6, fibre",
     ["Filling and energy-rich", "A good source of potassium"],
     ["Starchy. Treat it as the starch part of the meal, not as a vegetable", "People told to limit potassium should check with their doctor"],
     ["Serve with beans and greens rather than meat alone"]),

    # ---------------------------------------------------------------- legumes
    ("Red kidney beans", "Ibishyimbo", "legume", "🫘", "Red kidney beans",
     "A cornerstone of Rwandan nutrition: protein, iron and fibre at a low price.",
     "Plant protein, iron, folate, fibre, potassium, zinc",
     ["Protein and fibre make meals filling and support steady blood sugar", "A key source of iron and folate", "Cheap, and keeps for months when dry"],
     ["Beans must be cooked thoroughly. Raw or undercooked kidney beans can cause severe stomach upset", "Can cause gas. Soaking and discarding the water helps", "The iron is absorbed better with vitamin C (tomato, orange, passion fruit)"],
     ["Soak overnight, discard the water, boil until very soft", "Pair with a vitamin C food to help iron absorption"]),
    ("Peas", "Amashaza", "legume", "🟢", "Peas",
     "Small legumes with protein and fibre.",
     "Plant protein, fibre, folate, iron, vitamin K",
     ["Protein and fibre in a small package", "Cheap, and they can be dried"],
     ["Cook dried peas thoroughly", "May cause gas for some people"],
     ["Add to stews or mash into soups"]),
    ("Groundnuts", "Ubunyobwa", "legume", "🥜", "Groundnuts",
     "Energy-dense legume with protein and healthy fats.",
     "Protein, unsaturated fat, vitamin E, niacin, magnesium",
     ["Adds protein and healthy fat to vegetable dishes", "Helps you feel full"],
     ["One of the most common serious food allergies. Never give to someone who is allergic", "Groundnuts stored in damp conditions can grow mould that makes aflatoxins. Discard any that are mouldy, discoloured or taste bitter", "Whole nuts are a choking risk for small children. Use smooth paste, thinly spread", "Very energy-dense. Use small amounts if you are watching weight"],
     ["Buy from clean, dry sources and store airtight"]),

    # ---------------------------------------------------------------- protein
    ("Eggs", "Amagi", "protein", "🥚", "Eggs",
     "A complete, affordable protein.",
     "Complete protein, vitamin B12, vitamin D, choline, iron, vitamin A",
     ["Affordable high-quality protein that is useful for growing children", "Contains choline, important for brain development"],
     ["Cook until the white and yolk are firm, especially for children, older people, pregnant women and anyone with a weak immune system", "Egg allergy is common in infants. Follow your clinic's advice about introducing it", "People told to limit cholesterol should ask their doctor how many eggs suit them"],
     ["Boil or scramble with little oil", "Add vegetables to stretch it"]),
    ("Tilapia (Lake Kivu)", "Tilapiya", "protein", "🐟", "Tilapia (Lake Kivu)",
     "A freshwater fish: lean protein with vitamin B12.",
     "Lean protein, vitamin B12, selenium, phosphorus",
     ["Lean protein that is lower in fat than many meats", "Good for heart-friendly meals when grilled or steamed"],
     ["Cook fully. Do not eat raw or lightly cooked fish", "Check for bones, especially when feeding children", "Buy fresh fish from a clean source and keep it cold"],
     ["Grill, steam or stew instead of deep frying"]),
    ("Small dried fish (isambaza)", "Isambaza", "protein", "🐠", "Small dried fish (isambaza)",
     "Small whole fish eaten with their bones, giving calcium and omega-3.",
     "Calcium (from bones), protein, omega-3 fats, iron, zinc",
     ["Eating the small bones gives calcium", "An affordable source of protein, iron and zinc"],
     ["Can be salty, especially when dried. Rinse and use less added salt", "Store dry and covered, and discard if it smells off or looks mouldy"],
     ["Add to vegetable stews or fry lightly with little oil"]),
    ("Chicken breast", "Inkoko", "protein", "🍗", "Chicken breast",
     "A lean meat that is high in protein.",
     "Lean protein, niacin, vitamin B6, selenium",
     ["High in protein and low in fat when the skin is removed"],
     ["Always cook through until no pink remains and juices run clear", "Wash hands and boards after touching raw chicken, and keep it away from salads"],
     ["Boil or grill and add vegetables"]),
    ("Goat meat", "Ihene", "protein", "🍖", "Goat meat",
     "A traditional red meat that supplies iron and zinc.",
     "Protein, iron, zinc, vitamin B12",
     ["Haem iron from meat is easy for the body to absorb", "Good source of zinc"],
     ["Red meat can be high in saturated fat. Choose lean cuts and modest portions if you have heart or cholesterol concerns", "Cook thoroughly"],
     ["Slow cooking in broth with vegetables makes tough cuts tender"]),

    # ---------------------------------------------------------------- dairy and others
    ("Milk", "Amata", "dairy", "🥛", "Milk",
     "A source of calcium, protein and vitamin B12.",
     "Calcium, protein, vitamin B12, riboflavin, iodine",
     ["Calcium supports bones and teeth", "Useful protein for growing children"],
     ["Raw (unboiled, unpasteurised) milk can carry harmful germs. Boil it, or buy pasteurised milk", "Some people are lactose intolerant. Fermented milk (ikivuguto) is often easier to tolerate", "Milk is not a replacement for breast milk in babies under one year"],
     ["Boil raw milk before drinking and keep it cold"]),
    ("Yoghurt (ikivuguto)", "Ikivuguto", "dairy", "🥛", "Yoghurt (ikivuguto)",
     "Traditional fermented milk.",
     "Calcium, protein, probiotic bacteria, vitamin B12",
     ["Fermented, so it is often easier to digest than plain milk", "Good source of calcium"],
     ["Make or buy from a clean source. Shop yoghurts can have a lot of added sugar, so check the label"],
     ["Keep cold, and use plain yoghurt with fruit instead of sweetened ones"]),
    ("Honey", "Ubuki", "other", "🍯", "Honey",
     "A natural sweetener, but still a sugar.",
     "Sugars (mainly fructose and glucose), tiny amounts of other compounds",
     ["Tastes sweeter than sugar, so a small amount goes a long way"],
     ["Never give honey to babies under 12 months. It can cause infant botulism", "Honey is still sugar. Keep to small amounts, especially with diabetes", "Unclear or poorly stored honey can be adulterated. Buy from a source you trust"],
     ["A teaspoon in tea or porridge is plenty"]),
    ("Ginger", "Tangawizi", "other", "🫚", "Ginger",
     "A warming root used in tea and cooking.",
     "Plant compounds such as gingerols",
     ["Many people find ginger tea settles mild nausea, including morning sickness"],
     ["Large amounts or supplements can interact with blood-thinning medicines. Ask your doctor", "Not a treatment for any illness"],
     ["Slice fresh ginger into hot water and steep for 10 minutes"]),
]

# title, emoji, category, summary, body (one paragraph per line; "- " starts a bullet)
GUIDES = [
    ("Build a balanced plate", "🍽️", "Basics",
     "A simple way to check any meal.",
     """Look at your plate before you eat. A good everyday plate has a bit of everything.
- About half: vegetables and fruit, in different colours
- About a quarter: a starchy food such as sweet potato, matoke, maize or sorghum
- About a quarter: protein, such as beans, peas, eggs, fish, milk or lean meat
- Use only a little oil, salt and sugar
Eating a variety is more important than any single "superfood". Different foods give different vitamins and minerals.
This is general advice. If a doctor or dietitian gave you a personal plan, follow that."""),
    ("Why variety and colour matter", "🌈", "Basics",
     "No single food has everything.",
     """Foods of different colours tend to bring different nutrients.
- Dark green leaves (dodo, isombe, spinach): iron, folate, calcium
- Orange foods (carrots, pumpkin, orange sweet potato, mango, papaya): vitamin A
- Red foods (tomatoes): vitamin C and plant antioxidants
- Beans and peas: protein, iron and fibre
Try to eat several colours each day and change what you buy through the seasons. It is also usually cheaper."""),
    ("Food safety at home", "🧼", "Safety",
     "Many illnesses come from how food is handled, not from the food itself.",
     """These habits prevent most stomach illnesses.
- Wash your hands with soap before cooking and eating, and after the toilet
- Boil drinking water if it is not from a safe, treated source
- Boil raw milk before drinking
- Cook meat, chicken, fish and eggs until fully cooked
- Keep raw meat and fish away from foods you eat raw
- Cover cooked food, and eat it soon or keep it cold
- Throw away mouldy grains, maize flour and groundnuts: mould can make toxins that cooking does not remove
- Beans and cassava leaves must be cooked thoroughly
If someone has severe diarrhoea, give plenty of safe fluids and go to a health centre. Babies and older people need care sooner."""),
    ("Water and sugary drinks", "💧", "Basics",
     "What you drink adds up.",
     """Water is the best drink for most people.
- Drink water regularly through the day, more in hot weather or when you are active
- Soft drinks and many packaged juices contain a lot of sugar. Treat them as an occasional treat
- Whole fruit is better than fruit juice, because you keep the fibre
- Tea and coffee are fine for most adults. Limit added sugar
- Avoid alcohol if you are pregnant, and keep it away from children
Needs vary with age, climate and health conditions. Ask your clinic if you have kidney or heart disease before changing how much you drink."""),
    ("Reading a food label", "🏷️", "Basics",
     "How to check packaged foods quickly.",
     """Packaged food can hide a lot of sugar, salt and fat.
- Ingredients are listed from the largest amount to the smallest. If sugar is near the start, the product is very sweet
- Look at sugar, salt (sodium) and fat per serving or per 100 g
- Compare two products using the same measure, for example per 100 g
- Fewer ingredients that you recognise is usually a better sign
- "Natural" or "healthy" on the front of the pack does not guarantee anything. Read the back
- Check the best-before and use-by date, and do not buy damaged tins or packs"""),
    ("Eating well on a small budget", "💰", "Budget",
     "Healthy eating does not have to be expensive.",
     """Some of the most nutritious foods in Rwanda are also the cheapest.
- Beans, peas and groundnut paste give protein for less than meat
- Local leafy greens (dodo, isombe, cabbage) are cheap and nutrient-rich
- Buy fruit and vegetables in season, when they are cheapest and freshest
- Cook with what you already have first, and plan to use leftovers
- Buy staples like flour and beans in larger amounts if you can store them dry
- Grow a few greens or herbs at home if you have space
- Skip sugary drinks and snacks, which cost a lot and add little nutrition"""),
    ("Using NutriKits safely with a health condition", "🩺", "Safety",
     "Our meals are suggestions, not treatment.",
     """If you have diabetes, high blood pressure, kidney disease, heart disease, anaemia or are pregnant, food is only one part of your care.
- Talk to your doctor, nurse or dietitian before changing your diet
- Do not stop or change medicines because of a meal or a food fact on this site
- Health focus tags are general. They are not a diagnosis and not a prescription
- If you have a food allergy, add the food to "ingredients to avoid" and still read every label yourself
- Calories and amounts are estimates
- If you feel unwell after eating, get medical help
In an emergency, go to the nearest health facility immediately."""),
    ("Feeding babies and young children", "👶", "Families",
     "General points. Your clinic knows your child best.",
     """The first years are important, and every child is different.
- Health authorities such as the WHO recommend breast milk alone for the first 6 months, if possible
- From about 6 months, add soft, mashed family foods while continuing to breastfeed
- Include foods rich in iron, such as beans, eggs, fish and green leaves
- Do not give honey to babies under 12 months
- Avoid whole nuts, whole grapes and raw carrot pieces for small children because of choking
- Do not add salt or sugar to baby food
- Use the child health card and visit the clinic for growth checks and vaccinations
Ask your clinic about allergies, feeding difficulties or slow growth."""),
]


# ---------------------------------------------------------------------------------------------
# Kinyarwanda starter text. DRAFT: written by an AI assistant, NOT reviewed by a native speaker
# or a nutrition professional. Have both check it, then edit it in the Django admin.
# ---------------------------------------------------------------------------------------------
FOCUS_RW = {
    "diabetes": ("Ku bafite diyabete", "Amafunguro adatuma isukari izamuka vuba kandi afite fibre nyinshi"),
    "hypertension": ("Umuvuduko w'amaraso", "Amafunguro afite umunyu muke na potasiyumu nyinshi"),
    "anaemia": ("Kongera amaraso (ubutare)", "Amafunguro arimo ubutare na vitamini C nyinshi"),
    "maternal": ("Ababyeyi batwite", "Folate, kalisiyumu na poroteyine ku babyeyi"),
    "child": ("Imirire y'abana", "Amafunguro afasha abana gukura neza"),
    "weight": ("Kugenzura ibiro", "Amafunguro ahaza afite karori zigenzurwa"),
    "heart": ("Ubuzima bw'umutima", "Amavuta meza, n'amavuta make yangiza umutima"),
}

FOOD_SUMMARY_RW = {
    "Avocado": "Urubuto rworoshye rurimo amavuta meza, fibre na potasiyumu.",
    "Banana (ripe)": "Urubuto ruryoshye rutanga imbaraga na potasiyumu vuba.",
    "Mango": "Urubuto rw'igihe rurimo vitamini C na karotenoyidi nyinshi.",
    "Passion fruit": "Urubuto rusharira ruhumura neza, utubuto twarwo dufite fibre nyinshi.",
    "Pineapple": "Urubuto rufite amazi menshi n'uburyohe, rurimo vitamini C nyinshi.",
    "Papaya": "Urubuto rworoshye kandi ruryoshye, rurimo vitamini C na karotenoyidi nyinshi.",
    "Orange": "Urubuto rwa citrus rumenyerewe rutanga vitamini C nyinshi.",
    "Amaranth leaves": "Imboga gakondo y'amababi ifite intungamubiri nyinshi.",
    "Cassava leaves": "Amababi y'imyumbati asekuye akoreshwa mu isombe, arimo poroteyine, vitamini n'imyunyu ngugu.",
    "Spinach": "Imboga y'amababi yoroshye irimo vitamini nyinshi.",
    "Cabbage": "Imboga ihendutse kandi imara igihe, irimo vitamini C na fibre nyinshi.",
    "Carrot": "Umuzi uryohereye urimo karotenoyidi nyinshi.",
    "Tomato": "Ikiribwa cy'ingenzi giha amafunguro uburyohe, vitamini C na lycopene.",
    "Eggplant": "Imboga yoroshye ifata neza ibirungo.",
    "Pumpkin": "Igihaza cyoroshye kandi gisomye, gifite karotenoyidi nyinshi.",
    "Onion": "Ikirungo gikoreshwa mu mafunguro hafi ya yose.",
    "Garlic": "Ikirungo gikomeye gikoreshwa gike.",
    "Sweet potato": "Igihingwa gihaza; ibijumba bifite ibara rya orange birimo vitamini A nyinshi.",
    "Irish potato": "Ikiribwa gisanzwe gihaza kandi gihendutse.",
    "Maize flour": "Ifu y'ibigori ikorwamo ubugari n'igikoma.",
    "Sorghum flour": "Ifu y'amasaka gakondo, nta gluteni irimo.",
    "Green banana (matoke)": "Ibitoki bitetse, ibiribwa by'ibanze mu Rwanda hose.",
    "Red kidney beans": "Ibishyimbo ni ingenzi mu mirire y'Abanyarwanda: bitanga poroteyine, ubutare na fibre ku giciro gito.",
    "Peas": "Ibinyamisogwe bito birimo poroteyine na fibre.",
    "Groundnuts": "Ibinyamisogwe bitanga imbaraga nyinshi, poroteyine n'amavuta meza.",
    "Eggs": "Poroteyine yuzuye kandi ihendutse.",
    "Tilapia (Lake Kivu)": "Ifi y'amazi meza: poroteyine idafite amavuta menshi na vitamini B12.",
    "Small dried fish (isambaza)": "Amafi mato arribwa n'amagufwa yayo, atanga kalisiyumu na omega-3.",
    "Chicken breast": "Inyama y'inkoko ifite poroteyine nyinshi.",
    "Goat meat": "Inyama gakondo itanga ubutare na zinc.",
    "Milk": "Itanga kalisiyumu, poroteyine na vitamini B12.",
    "Yoghurt (ikivuguto)": "Amata aremye gakondo.",
    "Honey": "Isukari karemano y'ubuki, ariko iracyari isukari.",
    "Ginger": "Umuzi w'ubushyuhe ukoreshwa mu cyayi no mu guteka.",
}

GUIDE_RW = {
    "Build a balanced plate": ("Tegura isahani yuzuye intungamubiri", "Uburyo bworoshye bwo gusuzuma ifunguro iryo ari ryo ryose."),
    "Why variety and colour matter": ("Impamvu ibiribwa bitandukanye n'amabara ari ngombwa", "Nta kiribwa kimwe gifite byose."),
    "Food safety at home": ("Isuku n'umutekano w'ibiribwa mu rugo", "Indwara nyinshi zo mu nda ziterwa n'uko ibiribwa bitegurwa, si ibiribwa ubwabyo."),
    "Water and sugary drinks": ("Amazi n'ibinyobwa birimo isukari", "Ibyo unywa na byo biraharanirwa kubarwa."),
    "Reading a food label": ("Gusoma ibyanditse ku bipfunyitse", "Uko usuzuma vuba ibiribwa bipfunyitse."),
    "Eating well on a small budget": ("Kurya neza ufite amafaranga make", "Kurya neza ntibigomba guhenda."),
    "Using NutriKits safely with a health condition": ("Gukoresha NutriKits neza ufite uburwayi", "Amafunguro dutanga ni ibitekerezo, si ubuvuzi."),
    "Feeding babies and young children": ("Kugaburira impinja n'abana bato", "Amabwiriza rusange. Ivuriro ryawe ni ryo rizi umwana wawe neza."),
}
