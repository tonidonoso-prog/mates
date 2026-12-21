/* DIÀLEGS en anglès (21 des 2026): un personatge et parla i tu tries què li contestes (com «choose the reply» de Duolingo,
   sense micròfon). Anglès britànic, frases curtes. Personatges dels contes.
   Cada diàleg: id, en, ca, e (qui parla), c (color),
     t: torns [el que diu el personatge, en català, resposta bona, [dues que no lliguen], escena (emojis, opcional)].
   Les respostes dolentes han de ser clarament fora de lloc (no una altra resposta educada que també valdria). */
window.DIALEGS = [
  { id: "hello_pip", en: "Hello, Pip!", ca: "Hola, Pip!", e: "🦜", c: "#F2544A",
    t: [["Hello! How are you?", "Hola! Com estàs?", "I'm fine, thank you.", ["I'm a dog.", "It's blue."]],
        ["I'm Pip. Nice to meet you!", "Sóc en Pip. Encantat de conèixer-te!", "Nice to meet you too!", ["Good night!", "I'm a banana."]],
        ["Do you like parrots?", "T'agraden els lloros?", "Yes, I do!", ["Yes, it is!", "I'm hungry!"]],
        ["Goodbye! See you tomorrow!", "Adéu! Fins demà!", "Bye, Pip!", ["Good morning, Pip!", "I'm fine, thank you."]]] },

  { id: "shop", en: "At the Shop", ca: "A la botiga", e: "🐵", c: "#12A982",
    t: [["Good morning! Can I help you?", "Bon dia! Què volies?", "Yes, please. Can I have an apple?", ["No, I'm a cat.", "Good night!"], "🍎 🍌 🥕"],
        ["Here you are. A red apple.", "Aquí la tens. Una poma vermella.", "Thank you!", ["Sorry!", "I'm seven."], "🍎"],
        ["Do you want a banana too?", "També vols un plàtan?", "No, thank you.", ["No, it isn't.", "I'm a banana."], "🍌"],
        ["Goodbye! Have a nice day!", "Adéu! Que passis un bon dia!", "Goodbye!", ["Hello!", "Yes, please."]]] },

  { id: "toby_pet", en: "Toby's Questions", ca: "Les preguntes d'en Toby", e: "🐶", c: "#F59A23",
    t: [["Hi! I'm Toby. I'm a dog.", "Hola! Sóc en Toby. Sóc un gos.", "Hi, Toby!", ["Goodbye, Toby!", "Thank you, Toby!"]],
        ["How old are you?", "Quants anys tens?", "I'm seven.", ["I'm fine.", "It's blue."]],
        ["I'm three. Have you got a pet?", "Tinc tres anys. Tens una mascota?", "Yes, I've got a cat.", ["Yes, I am.", "It's raining."], "🐱"],
        ["Cool! What's your cat's name?", "Que guai! Com es diu el teu gat?", "Her name is Kiki.", ["It's orange.", "I'm hungry."], "🐱"]] },

  { id: "lulu_colours", en: "Lulu's Favourite Colour", ca: "El color preferit de la Lulu", e: "🐸", c: "#2F8FEA",
    t: [["What's your favourite colour?", "Quin és el teu color preferit?", "My favourite colour is blue.", ["I'm fine, thank you.", "It's a frog."], "💙"],
        ["My favourite colour is green! Look at me!", "El meu color preferit és el verd! Mira'm!", "You are green!", ["You are pink!", "You are a duck!"]],
        ["What colour is the sun?", "De quin color és el sol?", "It's yellow.", ["It's black.", "I'm yellow."], "☀️"],
        ["Well done! Bye!", "Molt bé! Adéu!", "Bye, Lulu!", ["Hello, Lulu!", "Yes, please."]]] },

  { id: "leo_sad", en: "Leo Is Sad", ca: "En Leo està trist", e: "🦁", c: "#7A5AF0",
    t: [["Hello. I'm sad.", "Hola. Estic trist.", "Oh no! Why are you sad?", ["I like cake.", "I'm a lion."], "😢"],
        ["I can't find my teddy bear.", "No trobo el meu osset.", "Let's look together!", ["Good night!", "I like cake."], "🧸 ❓"],
        ["Look! It's under the bed!", "Mira! És sota el llit!", "Hooray!", ["Oh no!", "Sorry!"], "🛏️ 🧸"],
        ["Thank you! I'm happy now.", "Gràcies! Ara estic content.", "You're welcome!", ["I'm sorry.", "How old are you?"], "😀"]] },

  { id: "rosie_lunch", en: "Lunch with Rosie", ca: "Dinar amb la Rosie", e: "🐰", c: "#E8478B",
    t: [["I'm hungry. Are you hungry?", "Tinc gana. Tu tens gana?", "Yes, I am.", ["Yes, I do.", "It's red."]],
        ["Do you like carrots?", "T'agraden les pastanagues?", "Yes, I do. I love carrots!", ["Yes, it is.", "I'm tired."], "🥕"],
        ["Here you are. A big carrot.", "Té. Una pastanaga gran.", "Thank you, Rosie!", ["Goodbye, Rosie!", "I'm seven."], "🥕"],
        ["Do you want some water?", "Vols una mica d'aigua?", "Yes, please.", ["Yes, I am.", "It's a carrot."], "💧"]] },

  { id: "kiki_weather", en: "What's the Weather Like?", ca: "Quin temps fa?", e: "🐱", c: "#5AB8E8",
    t: [["Look outside! What's the weather like?", "Mira fora! Quin temps fa?", "It's raining.", ["It's Monday.", "It's a cat."], "🌧️"],
        ["Have you got an umbrella?", "Tens un paraigua?", "Yes, I have.", ["Yes, I am.", "Yes, it is."], "☂️"],
        ["Now it's sunny! Let's go to the park!", "Ara fa sol! Anem al parc!", "Good idea!", ["Good night!", "I'm a cat."], "☀️ 🌳"],
        ["Can you see the rainbow?", "Veus l'arc de Sant Martí?", "Yes! It's beautiful!", ["Yes! It's a dog!", "I'm hungry!"], "🌈"]] },

  { id: "pip_birthday", en: "Pip's Birthday", ca: "L'aniversari d'en Pip", e: "🦜", c: "#F2544A",
    t: [["It's my birthday today!", "Avui és el meu aniversari!", "Happy birthday, Pip!", ["Good morning, Pip!", "Sorry, Pip!"], "🎂"],
        ["Thank you! I'm seven today.", "Gràcies! Avui faig set anys.", "Wow, seven! Here is your present!", ["I'm sorry.", "It's raining."], "🎁"],
        ["Oh, a ball! I love it!", "Oh, una pilota! M'encanta!", "Let's play!", ["Let's sleep!", "Good night!"], "⚽"],
        ["Do you want some cake?", "Vols una mica de pastís?", "Yes, please!", ["Yes, I am!", "It's my birthday!"], "🍰"]] },

  { id: "school", en: "Good Morning, Class!", ca: "Bon dia, classe!", e: "🧑‍🏫", c: "#12A982",
    t: [["Good morning, class!", "Bon dia, classe!", "Good morning!", ["Good night!", "Goodbye!"]],
        ["Have you got a pencil?", "Tens un llapis?", "Yes, I have.", ["Yes, I am.", "Yes, it is."], "✏️"],
        ["What colour is your pencil?", "De quin color és el teu llapis?", "It's yellow.", ["It's a pencil.", "I'm yellow."], "✏️"],
        ["Well done! Goodbye, class!", "Molt bé! Adéu, classe!", "Goodbye!", ["Good morning!", "Thank you, I'm fine."]]] },

  { id: "zoo", en: "At the Zoo", ca: "Al zoo", e: "🐘", c: "#7A5AF0",
    t: [["Hello! Do you like elephants?", "Hola! T'agraden els elefants?", "Yes, I do! You are very big!", ["Yes, it is!", "You are very small!"]],
        ["How many legs have I got?", "Quantes potes tinc?", "You've got four legs.", ["You've got two legs.", "I'm four."]],
        ["I like bananas. Do you like bananas?", "M'agraden els plàtans. A tu t'agraden?", "Yes, I like bananas too!", ["Yes, I am a banana!", "It's cold!"], "🍌"],
        ["Bye! Come back soon!", "Adéu! Torna aviat!", "Bye, Elephant!", ["Hello, Elephant!", "Yes, please."]]] },

  { id: "bedtime", en: "Bedtime", ca: "Hora d'anar a dormir", e: "👩", c: "#3B2A5C",
    t: [["It's eight o'clock. Bedtime!", "Són les vuit. A dormir!", "Can I have a story, please?", ["Good morning, Mum!", "Let's go to school!"], "🌙"],
        ["OK! Which book do you want?", "D'acord! Quin llibre vols?", "This book, please.", ["It's sunny.", "I'm seven."], "📕"],
        ["The end! Are you tired?", "Fi! Tens son?", "Yes, I am.", ["Yes, I do.", "Yes, it is."], "🥱"],
        ["Good night! Sleep well!", "Bona nit! Que dormis bé!", "Good night, Mum!", ["Good morning, Mum!", "Happy birthday, Mum!"], "😴"]] },

  { id: "clothes_shop", en: "A New Coat", ca: "Un abric nou", e: "🐵", c: "#B8741A",
    t: [["Hello! Can I help you?", "Hola! Què volies?", "I want a new coat, please.", ["Good night!", "I'm a coat."], "🧥"],
        ["What colour do you like?", "Quin color t'agrada?", "I like blue.", ["I like apples.", "I'm blue."]],
        ["Here you are. A blue coat!", "Aquí el tens. Un abric blau!", "Thank you! It's very nice.", ["Sorry! It's a dog.", "Good morning!"]],
        ["Goodbye!", "Adéu!", "Bye!", ["Hello!", "Yes, please."]]] },
];
