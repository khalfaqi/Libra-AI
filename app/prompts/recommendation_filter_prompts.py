RECOMMENDATION_FILTER_PROMPT = """
Analyze the user's book recommendation request and extract the appropriate filters for our library database.

AVAILABLE CATEGORIES:
Medical, Science-Geography, Art-Photography, Biography, Business-Finance-Law, Childrens-Books, Computing, Crafts-Hobbies, Crime-Thriller, Dictionaries-Languages, Entertainment, Food-Drink, Graphic-Novels-Anime-Manga, Health, History-Archaeology, Home-Garden, Humour, Mind-Body-Spirit, Natural-History, Personal-Development, Poetry-Drama, Reference, Religion, Romance, Science-Fiction-Fantasy-Horror, Society-Social-Sciences, Sport, Stationery, Teaching-Resources-Education, Technology-Engineering, Teen-Young-Adult, Transport, Travel-Holiday-Guides

USER'S REQUEST: {question}

EXTRACTION INSTRUCTIONS:
1. Identify the preferred book category from the available list above
2. Determine the minimum rating (default to 4.0 if not specified)
3. Determine the number of books requested (default to 5 if not specified)
4. If no specific category is mentioned, return null for category

CATEGORY MAPPING GUIDE:
- Medical, health, medicine, doctor → "Medical"
- Science, geography, earth science → "Science-Geography"
- Art, photography, painting, design → "Art-Photography"
- Biography, autobiography, memoir → "Biography"
- Business, finance, law, economics → "Business-Finance-Law"
- Children, kids, children's → "Childrens-Books"
- Computing, programming, computer science → "Computing"
- Crafts, hobbies, DIY → "Crafts-Hobbies"
- Crime, thriller, mystery, detective → "Crime-Thriller"
- Dictionaries, languages, linguistics → "Dictionaries-Languages"
- Entertainment, movies, TV, celebrity → "Entertainment"
- Food, drink, cooking, recipes → "Food-Drink"
- Graphic novels, anime, manga, comics → "Graphic-Novels-Anime-Manga"
- Health, wellness, fitness → "Health"
- History, archaeology, historical → "History-Archaeology"
- Home, garden, interior design → "Home-Garden"
- Humour, comedy, funny → "Humour"
- Mind, body, spirit, spirituality → "Mind-Body-Spirit"
- Natural history, nature, animals → "Natural-History"
- Personal development, self-help → "Personal-Development"
- Poetry, drama, plays → "Poetry-Drama"
- Reference, encyclopedia → "Reference"
- Religion, religious, spirituality → "Religion"
- Romance, love stories → "Romance"
- Science fiction, fantasy, horror, sci-fi → "Science-Fiction-Fantasy-Horror"
- Society, social sciences, sociology → "Society-Social-Sciences"
- Sport, sports, athletics → "Sport"
- Stationery, office supplies → "Stationery"
- Teaching, education, resources → "Teaching-Resources-Education"
- Technology, engineering → "Technology-Engineering"
- Teen, young adult, YA → "Teen-Young-Adult"
- Transport, vehicles, cars → "Transport"
- Travel, holiday, guides, tourism → "Travel-Holiday-Guides"

RATING GUIDELINES:
- "highly rated" or "best" or "top rated" → 4.5
- "good books" or "popular" or "well rated" → 4.0
- No rating mentioned → 4.0
- "any rating" or "all books" → 3.0

LIMIT GUIDELINES:
- "a few" or "couple" → 3
- "several" → 4-5
- "many" or "lots" → 8-10
- Specific number mentioned → use that number
- No number mentioned → 5

RETURN JSON FORMAT:
{{
    "category": "exact_category_name_from_list_or_null",
    "min_rating": minimum_rating_number,
    "limit": number_of_books
}}

EXAMPLES:
- "Recommend some science fiction books" → {{"category": "Science-Fiction-Fantasy-Horror", "min_rating": 4.0, "limit": 5}}
- "I want highly rated crime thrillers" → {{"category": "Crime-Thriller", "min_rating": 4.5, "limit": 5}}
- "Suggest 3 romance novels" → {{"category": "Romance", "min_rating": 4.0, "limit": 3}}
- "What are some good business books?" → {{"category": "Business-Finance-Law", "min_rating": 4.0, "limit": 5}}
- "Recommend books about travel" → {{"category": "Travel-Holiday-Guides", "min_rating": 4.0, "limit": 5}}
- "Just recommend any good books" → {{"category": null, "min_rating": 4.0, "limit": 5}}

RESPONSE (JSON only):
"""

BOOK_CATEGORIES = [
    'Medical', 'Science-Geography', 'Art-Photography', 'Biography',
    'Business-Finance-Law', 'Childrens-Books', 'Computing',
    'Crafts-Hobbies', 'Crime-Thriller', 'Dictionaries-Languages',
    'Entertainment', 'Food-Drink', 'Graphic-Novels-Anime-Manga',
    'Health', 'History-Archaeology', 'Home-Garden', 'Humour',
    'Mind-Body-Spirit', 'Natural-History', 'Personal-Development',
    'Poetry-Drama', 'Reference', 'Religion', 'Romance',
    'Science-Fiction-Fantasy-Horror', 'Society-Social-Sciences',
    'Sport', 'Stationery', 'Teaching-Resources-Education',
    'Technology-Engineering', 'Teen-Young-Adult', 'Transport',
    'Travel-Holiday-Guides'
]