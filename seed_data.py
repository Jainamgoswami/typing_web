"""Seed TYPEFLOW with passages, lessons, achievements, and sample data.

Run: python seed_data.py
"""
from datetime import date, datetime, timedelta
from app import create_app
from app.extensions import db
from app.models import TypingPassage, Lesson, PracticeExercise, Achievement, DailyChallenge


def count_words(text):
    return len((text or "").split())


def make_passage(title, text, difficulty, language, category):
    return TypingPassage(
        title=title,
        text=text.strip(),
        difficulty=difficulty,
        language=language,
        category=category,
        word_count=count_words(text),
        char_count=len(text.strip()),
        is_active=True,
    )


EASY = [
    ("Morning Walk", "Every morning I wake up early and go for a short walk. The air feels fresh and cool. I like to hear the birds sing and watch the sun rise. It is a simple habit that makes me feel happy and ready for the day.", "Daily life"),
    ("My Best Friend", "My best friend and I like to play games after school. We laugh, share snacks, and help each other with homework. When I feel sad, my friend knows how to make me smile. Good friends make life bright and fun.", "Friends"),
    ("A Good Book", "I enjoy reading books in my free time. A good book can take me to new places and teach me new things. Sometimes I read at home, and sometimes I read in the park. Reading helps me relax and learn every day.", "Hobbies"),
    ("Family Dinner", "Every evening my family sits together for dinner. We talk about our day and share funny stories. My mother cooks tasty food, and my father helps set the table. These small moments make our home warm and full of love.", "Family"),
    ("The School Day", "School starts at eight in the morning. I like seeing my teachers and friends in class. We read, write, and learn new things together. When the bell rings, I feel proud of what I learned that day.", "School"),
    ("A Rainy Day", "Today the rain is falling softly outside my window. The trees look green and clean. I like to sit with a cup of tea and listen to the rain. It makes the whole day feel calm and peaceful.", "Nature"),
    ("My Pet Dog", "I have a small dog named Max. He likes to run in the yard and play with his ball. Every day I feed him and take him for a walk. Max is always happy to see me, and that makes me smile.", "Daily life"),
    ("Cooking with Mom", "On Sundays I help my mom cook in the kitchen. We wash the vegetables, cut them, and make a simple meal. I like learning new recipes from her. Cooking together is fun and makes us feel close.", "Family"),
    ("The Park", "The park near my house is a nice place to play. There are tall trees, green grass, and a small pond. Children run and laugh while parents sit on benches. I love going there in the evening.", "Nature"),
    ("Learning to Type", "Typing is a useful skill for everyone. When I practice every day, my fingers move faster on the keys. I try to look at the screen and not at my hands. Little by little, I am getting better.", "School"),
    ("A Sunny Morning", "The sun is bright and the sky is blue. I open my window and feel the warm light on my face. It is a good day to go outside and play. A sunny morning always gives me energy.", "Nature"),
    ("My Favorite Hobby", "Drawing is my favorite hobby. I like to draw flowers, animals, and houses. When I draw, I feel calm and happy. My family says my pictures are getting better every week.", "Hobbies"),
    ("Helping at Home", "I help my parents at home every day. I make my bed, clean my room, and put my toys away. Helping at home teaches me to be responsible. It also makes my parents proud of me.", "Family"),
    ("The Little Garden", "We have a little garden behind our house. My mother grows flowers and my father grows tomatoes. I water the plants every day after school. Watching them grow makes me feel happy and patient.", "Nature"),
    ("A Fun Weekend", "Last weekend we went to the beach. We played in the sand and watched the waves. I found small shells and kept them in my pocket. It was a fun day that I will always remember.", "Daily life"),
    ("Music Time", "I like to listen to music when I do my homework. Soft music helps me focus and feel calm. Sometimes I sing along with my favorite songs. Music makes even a busy day feel lighter.", "Hobbies"),
    ("At the Library", "The library is a quiet place full of books. I go there to read and learn new things. The librarian is kind and helps me find good stories. I always leave the library with a smile.", "School"),
    ("My Bicycle", "I got a new bicycle for my birthday. It is blue and very fast. I ride it around my street with my friends. Riding my bicycle makes me feel free and happy.", "Hobbies"),
    ("A Kind Neighbor", "Our neighbor is a kind old man. He waves at us every morning and gives us fresh fruit from his tree. Sometimes he tells us stories about when he was young. We are lucky to have him nearby.", "Daily life"),
    ("Bedtime Routine", "Before I go to bed, I brush my teeth and put on my pajamas. Then I read a short story with my mother. She gives me a hug and says good night. I fall asleep feeling safe and loved.", "Family"),
]

MEDIUM = [
    ("The Power of Practice", "Learning a new skill takes time, patience, and steady effort. When people practice every day, they begin to notice small improvements that build confidence. Even a few minutes of focused practice can make a real difference over time. The key is to stay consistent and not give up when progress feels slow.", "Productivity"),
    ("Technology in Daily Life", "Technology has changed the way people communicate, learn, and work. Modern tools allow individuals to access information quickly and complete tasks more efficiently. However, it is still important to use these tools wisely and maintain a healthy balance. Good habits help people benefit from technology without feeling overwhelmed.", "Technology"),
    ("A Healthy Routine", "A healthy routine can improve both the body and the mind. Simple habits such as waking up early, drinking enough water, and taking short walks can increase energy throughout the day. Planning tasks in advance also reduces stress and helps people stay organized. Small choices often lead to meaningful long-term results.", "Lifestyle"),
    ("The Value of Reading", "Reading regularly is one of the best ways to expand knowledge and improve language skills. Books, articles, and essays expose readers to new ideas and different points of view. Reading also strengthens focus because it requires attention and imagination. People who read often usually become better writers and communicators.", "Education"),
    ("Teamwork at Work", "Teamwork plays an important role in many workplaces. When people share ideas and support one another, they can solve problems more effectively. Clear communication helps prevent confusion and builds trust within a group. A strong team can achieve goals that would be difficult for one person alone.", "Communication"),
    ("Protecting the Environment", "Protecting the environment is a shared responsibility. Simple actions like reducing waste, saving water, and using less plastic can have a positive impact. Communities can also plant trees and keep public spaces clean. When everyone contributes, the natural world becomes healthier for future generations.", "Environment"),
    ("Learning from Mistakes", "Mistakes are a natural part of learning. Instead of feeling discouraged, people can use mistakes as opportunities to improve. By understanding what went wrong, they can make better decisions next time. This mindset builds resilience and helps people grow in school, work, and daily life.", "Education"),
    ("The Importance of Communication", "Good communication helps people build strong relationships. It involves not only speaking clearly but also listening with attention and respect. When people express their thoughts honestly, misunderstandings become less common. Effective communication creates trust and makes cooperation much easier.", "Communication"),
    ("Planning Your Day", "Planning the day can make a busy schedule feel more manageable. Writing down tasks and setting priorities helps people focus on what matters most. It also reduces the chance of forgetting important responsibilities. A simple plan can turn a stressful day into a productive one.", "Productivity"),
    ("Staying Curious", "Curiosity encourages people to explore new topics and ask useful questions. It can lead to creative ideas and better problem-solving skills. Curious learners do not stop at the first answer; they look deeper and try to understand how things work. This habit keeps the mind active and engaged.", "Education"),
    ("A Walk in Nature", "Spending time in nature can have a calming effect on the mind. A quiet walk through a park or along a river helps people slow down and breathe deeply. The sounds of birds and the movement of trees can reduce stress. Nature reminds us to pause and appreciate the world around us.", "Environment"),
    ("Building Good Habits", "Good habits are built through small actions repeated over time. Whether it is exercising, reading, or practicing typing, consistency matters more than intensity. People often make progress when they focus on simple daily routines. Over time, these routines become a natural part of life.", "Lifestyle"),
    ("The Digital Classroom", "Online learning has made education more accessible to many people. Students can attend classes, watch lessons, and submit assignments from almost anywhere. While this flexibility is helpful, it also requires discipline and good time management. A focused learning space can improve the online study experience.", "Education"),
    ("Saving Money Wisely", "Saving money is easier when people understand their needs and wants. Creating a simple budget can help track spending and prevent unnecessary purchases. Even small savings can grow over time and provide security during unexpected situations. Financial awareness gives people more control over their future.", "Lifestyle"),
    ("The Art of Listening", "Listening is a skill that many people overlook. When we listen carefully, we understand others better and respond more thoughtfully. Good listeners pay attention to words, tone, and body language. This makes conversations more meaningful and helps build stronger connections.", "Communication"),
    ("Travel and Learning", "Traveling to new places can teach lessons that books cannot always provide. Meeting different people and experiencing new cultures broadens the mind. It also encourages adaptability and open-minded thinking. Even a short trip can inspire fresh ideas and lasting memories.", "Lifestyle"),
    ("Healthy Use of Social Media", "Social media can be useful for staying connected and sharing information. However, spending too much time online can affect focus and mood. Setting limits and choosing positive content can make the experience healthier. A balanced approach helps people enjoy the benefits without the drawbacks.", "Technology"),
    ("The Joy of Cooking", "Cooking at home can be both enjoyable and practical. It allows people to choose fresh ingredients and prepare meals that match their tastes. Trying new recipes can also be a creative activity. Sharing a homemade meal with others often brings a sense of comfort and connection.", "Lifestyle"),
    ("Setting Clear Goals", "Clear goals give direction and purpose to daily effort. When goals are specific and realistic, it becomes easier to measure progress. Breaking a large goal into smaller steps can make the process less overwhelming. Each completed step builds momentum and confidence.", "Productivity"),
    ("Kindness in Small Actions", "Kindness does not always require grand gestures. A friendly greeting, a helpful message, or a moment of patience can brighten someone's day. Small acts of kindness create a positive atmosphere in families, schools, and workplaces. Over time, these simple actions can strengthen entire communities.", "Communication"),
]

HARD = [
    ("Strategic Planning", "Effective organizational planning requires clarity, consistency, and a thorough understanding of the subject. Although technological advancements simplify information sharing, meaningful conversations still depend on thoughtful expression and critical reasoning. Leaders who balance measurable objectives with human insight are more likely to build durable progress.", "Business"),
    ("The Scientific Method", "Scientific investigation depends on careful observation, testable hypotheses, and repeatable evidence. Researchers must distinguish between correlation and causation while remaining open to revision when new data emerges. This disciplined approach allows knowledge to grow gradually, even when initial assumptions prove incomplete or incorrect.", "Science"),
    ("Data-Driven Decisions", "Modern organizations rely on structured data to evaluate performance and guide strategic choices. However, numbers alone cannot explain every nuance of human behavior or market change. Analysts must interpret metrics with context, question flawed assumptions, and communicate conclusions clearly to decision-makers who may not share the same technical background.", "Technology"),
    ("Professional Correspondence", "Clear professional correspondence reflects respect for both the reader's time and the importance of the subject. A well-composed message states its purpose early, supports claims with accurate details, and closes with a specific next step. Precision in tone and structure can prevent misunderstandings and strengthen working relationships across teams.", "Professional communication"),
    ("Research and Evidence", "Academic research advances through the careful examination of existing literature and the design of reliable studies. Scholars evaluate sources for credibility, methodology, and relevance before drawing conclusions. By acknowledging limitations and competing interpretations, a strong research argument earns trust and contributes constructively to ongoing debate.", "Research"),
    ("Learning Complex Skills", "Mastering a complex skill involves more than repeated exposure; it requires deliberate attention to weak areas and steady refinement of technique. Learners benefit from timely feedback, realistic goals, and the discipline to revisit fundamentals. Over time, deliberate practice transforms effortful actions into smoother, more reliable performance.", "Education"),
    ("Communication Across Teams", "Large projects often fail not because of technical obstacles, but because expectations remain unclear across departments. Regular updates, documented decisions, and shared definitions reduce ambiguity. When team members understand both their responsibilities and the reasoning behind them, coordination becomes more efficient and resilient under pressure.", "Business"),
    ("The Nature of Innovation", "Innovation rarely appears as a single sudden breakthrough. It usually emerges from sustained experimentation, practical constraints, and the willingness to combine ideas from different fields. Organizations that encourage thoughtful questioning and tolerate calculated failure create conditions where useful improvements can be tested and refined.", "Technology"),
    ("Critical Reading", "Critical reading requires readers to examine not only what an author claims, but also how evidence is presented and which assumptions remain unstated. A careful reader compares arguments with known facts and considers alternative explanations. This habit protects against shallow conclusions and supports more independent judgment.", "Education"),
    ("Financial Responsibility", "Sound financial management depends on realistic budgeting, regular review, and an understanding of long-term consequences. Short-term convenience can obscure future costs, while disciplined planning creates flexibility during uncertain periods. Individuals and organizations alike benefit when spending decisions align with clearly defined priorities.", "Business"),
    ("Measurement and Improvement", "Meaningful improvement begins with reliable measurement. Without consistent records, it is difficult to know whether a change produces real progress or merely feels productive. By tracking relevant indicators over time, teams can identify patterns, test adjustments, and focus their effort on the factors that genuinely matter.", "Research"),
    ("Writing with Clarity", "Clear writing is the result of intentional choices about structure, vocabulary, and sequence. Complex ideas become easier to understand when each paragraph develops one main point and transitions logically to the next. Editing is therefore not an optional final step, but an essential part of shaping thought for a specific audience.", "Professional communication"),
    ("Climate and Resources", "Environmental challenges involve interconnected systems of energy, agriculture, transportation, and consumption. Effective responses require both individual responsibility and coordinated policy. Because resources are limited, communities must weigh immediate needs against the long-term health of ecosystems and the well-being of future populations.", "Science"),
    ("Building Reliable Systems", "Reliable systems are designed with the expectation that components will eventually fail. Redundancy, monitoring, and clear recovery procedures reduce the impact of unexpected disruptions. Engineers must also document assumptions and test under realistic conditions, since theoretical robustness does not always survive contact with daily operation.", "Technology"),
    ("Ethical Reasoning", "Ethical decisions often involve competing obligations rather than a simple choice between right and wrong. Careful reasoning asks who is affected, what evidence is available, and which principles should guide the outcome. Honest reflection on potential bias helps individuals and institutions act with greater fairness and accountability.", "Research"),
    ("Negotiation and Trust", "Successful negotiation depends on preparation, active listening, and a clear understanding of shared interests. Positions may appear opposed while underlying needs remain compatible. When participants communicate transparently and honor commitments, negotiation becomes a constructive process rather than a contest of pressure.", "Professional communication"),
    ("Memory and Learning", "Human memory is strengthened through spacing, retrieval, and meaningful connection to prior knowledge. Rereading alone often creates a false sense of familiarity, while attempting to recall information reveals genuine gaps. Learners who distribute study sessions over time usually retain more than those who rely on a single intensive review.", "Education"),
    ("Organizational Change", "Change initiatives succeed when people understand the reason for a new direction and see how their roles will evolve. Clear communication, practical training, and visible support from leadership reduce uncertainty. Ignoring the human side of transition can undermine even a technically sound strategy.", "Business"),
    ("Research Integrity", "Research integrity requires honesty in collecting, analyzing, and reporting results. Selective reporting or unsupported claims can damage trust far beyond a single study. Transparent methods and careful peer review help protect the credibility of scientific inquiry and ensure that knowledge remains a shared public resource.", "Research"),
    ("Energy and Society", "Energy systems shape economic opportunity, public health, and environmental outcomes. Transitioning toward cleaner sources involves technical innovation as well as thoughtful planning for reliability and affordability. Societies must consider how infrastructure, policy, and consumer behavior work together to support a sustainable and equitable future.", "Science"),
]

VERY_HARD = [
    ("Technological Transformation", "Although technological innovation accelerates organizational transformation, its long-term effectiveness depends on strategic implementation, interdisciplinary collaboration, and the continuous evaluation of measurable outcomes. Consequently, professionals must distinguish between superficial optimization and sustainable improvements that genuinely strengthen operational efficiency.", "Artificial intelligence"),
    ("Epistemic Humility", "The pursuit of knowledge is inseparable from epistemic humility: an explicit recognition that even well-substantiated conclusions remain provisional under unforeseen evidence. In complex domains, confirmation bias and institutional inertia can quietly distort interpretation; rigorous inquiry therefore requires adversarial testing, transparent methodology, and a willingness to revise cherished frameworks.", "Philosophy"),
    ("Cybersecurity Resilience", "Modern cybersecurity can no longer be conceptualized as a perimeter defense against isolated intrusions; it is a continuous discipline of risk calibration, identity governance, and adversarial modeling. Organizations must assume compromise, instrument their environments for rapid detection, and rehearse containment procedures before a crisis renders theoretical playbooks obsolete.", "Cybersecurity"),
    ("Algorithmic Accountability", "When automated systems mediate credit, hiring, or clinical decisions, accountability cannot be delegated to the opacity of a model. Meaningful oversight demands documented feature selection, representative evaluation cohorts, and interpretable recourse for affected individuals, since statistical performance alone neither guarantees fairness nor establishes legitimate authority.", "Artificial intelligence"),
    ("Monetary Policy Tradeoffs", "Monetary policy operates within a landscape of competing objectives, wherein aggressive tightening may restrain inflation yet simultaneously suppress employment and investment. Policymakers must interpret lagging indicators with considerable caution, recognizing that distributional consequences often materialize unevenly across households, firms, and sovereign balance sheets.", "Economics"),
    ("Systems and Emergence", "In highly interconnected systems, aggregate behavior frequently cannot be inferred from isolated components, because feedback loops and nonlinear interactions generate emergent properties. Effective analysis therefore emphasizes topology, delay structures, and incentive alignment rather than relying exclusively on reductionist explanations that overlook adaptive dynamics.", "Advanced science"),
    ("Incentive Design", "Institutional performance is profoundly shaped by the incentives embedded within formal rules and informal norms. When measurement metrics become targets, organizations risk optimizing the indicator at the expense of the underlying objective; robust governance anticipates this displacement and pairs quantitative assessment with qualitative judgment.", "Economics"),
    ("Zero Trust Architecture", "A zero trust architecture rejects implicit privilege by continuously authenticating identities, verifying device posture, and enforcing least-privilege access at every boundary. Such a framework demands meticulous inventory, cryptographic assurance, and telemetry correlation; without disciplined operational execution, the terminology becomes decorative rather than protective.", "Cybersecurity"),
    ("Machine Learning Generalization", "Generalization in machine learning is governed less by memorization than by the alignment between inductive bias, data distribution, and the structure of the underlying task. Practitioners must scrutinize distributional shift, label noise, and spurious correlations, since deceptively high validation accuracy can collapse under modest environmental perturbation.", "Artificial intelligence"),
    ("The Ethics of Autonomy", "Autonomy is not merely the absence of external constraint but the capacity for deliberate reflection upon competing reasons and their consequences. In technological contexts, interfaces that quietly manipulate attention can erode agency even without explicit coercion, raising questions about consent, design responsibility, and the cultivation of reflective judgment.", "Philosophy"),
    ("Quantum Measurement", "Quantum measurement challenges classical assumptions by revealing that observable outcomes are shaped by the interaction between system, apparatus, and preparation. Interpretations diverge on whether the formalism describes knowledge, physical collapse, or branching histories; nevertheless, experimental predictions remain remarkably precise across increasingly controlled regimes.", "Advanced science"),
    ("Supply Chain Fragility", "Global supply chains optimize efficiency under assumptions of predictable continuity, yet concentrated dependencies and minimal inventory can amplify localized disruptions into systemic shortages. Resilient design therefore balances cost against redundancy, geographic diversification, and transparent information sharing among suppliers, regulators, and downstream producers.", "Economics"),
    ("Threat Modeling Discipline", "Effective threat modeling begins with an explicit account of assets, trust boundaries, adversarial capabilities, and plausible attack paths. By enumerating assumptions before implementation, engineering teams can prioritize mitigations according to actual exposure rather than following compliance checklists that poorly reflect their operational reality.", "Cybersecurity"),
    ("Interpretation and Evidence", "Evidence rarely speaks without interpretive frameworks, yet frameworks can harden into dogma when they are insulated from disconfirming cases. Responsible analysis distinguishes between the data, the inferential bridge, and the provisional conclusion, making each layer open to critique so that disagreement remains productive rather than merely rhetorical.", "Philosophy"),
    ("Neural Representation", "Contemporary models acquire distributed representations whose geometry encodes surprisingly nuanced regularities, yet the correspondence between these internal spaces and human conceptual structure remains contested. Rigorous evaluation must separate genuine compositional reasoning from superficial pattern matching, particularly when benchmark corpora permit shortcut solutions.", "Artificial intelligence"),
    ("Thermodynamic Constraints", "Thermodynamic constraints impose irreducible boundaries on computation, industrial processes, and energy conversion, regardless of architectural cleverness. As systems approach physical limits, improvements in efficiency demand co-design across materials, cooling, and workload scheduling, illustrating that abstract optimization is always anchored in material reality.", "Advanced science"),
    ("Market Expectations", "Asset prices incorporate not only present fundamentals but also collective expectations about future policy, liquidity, and risk tolerance. Because expectations are reflexive, a widely held belief can alter the very conditions it anticipates; analysts must therefore distinguish between self-fulfilling dynamics and durable structural change.", "Economics"),
    ("Cryptographic Assurance", "Cryptographic assurance rests on carefully specified primitives, rigorous proofs under explicit adversarial assumptions, and implementations resistant to side-channel leakage. History demonstrates that mathematically sound constructions can fail through poor randomness, flawed key management, or subtle protocol composition, making formal verification and operational hygiene complementary necessities.", "Cybersecurity"),
    ("Rational deliberation", "Rational deliberation requires more than consistency among stated preferences; it demands sensitivity to evidence, awareness of epistemic limits, and the humility to revise commitments when circumstances change. In pluralistic societies, institutions should facilitate reasoned disagreement rather than pretend that technical expertise alone can resolve value-laden tradeoffs.", "Philosophy"),
    ("Complex Technical Documentation", "High-quality technical documentation translates intricate architecture into actionable understanding without concealing tradeoffs or operational hazards. It specifies invariants, failure modes, and recovery expectations with precision, acknowledging that maintainers under time pressure require unambiguous contracts rather than aspirational prose detached from implementation behavior.", "Complex technical writing"),
]

LESSONS = [
    ("Introduction to Typing", "introduction-to-typing", "Start with the fundamentals of posture, technique, and consistency.", "<h2>What is touch typing?</h2><p>Touch typing means using all ten fingers to reach keys without looking at the keyboard. Your eyes stay on the screen, which improves speed and reduces fatigue.</p><h2>Core principles</h2><ul><li>Sit upright with feet flat and wrists relaxed.</li><li>Keep elbows near a 90-degree angle.</li><li>Use home row as your base position.</li><li>Prioritize accuracy before speed.</li></ul>", "easy", 1, 4, "asdf jkl; asdf jkl; the quick brown fox jumps over the lazy dog"),
    ("Keyboard Layout", "keyboard-layout", "Understand the QWERTY layout and key groups.", "<h2>The QWERTY layout</h2><p>Modern keyboards arrange letters in rows. The middle row is called the home row: A S D F G H J K L ; for the left and right hands.</p><h2>Key rows</h2><ul><li><strong>Number row:</strong> 1–0 and symbols.</li><li><strong>Top row:</strong> Q W E R T Y U I O P.</li><li><strong>Home row:</strong> A S D F G H J K L ;</li><li><strong>Bottom row:</strong> Z X C V B N M , . /</li></ul><p>Below you can see the recommended finger assignment.</p>", "easy", 2, 5, "qwerty asdfghjkl zxcvbnm 1234567890"),
    ("Finger Placement", "finger-placement", "Learn which finger is responsible for each key.", "<h2>Home row anchors</h2><p>Place your left index finger on <strong>F</strong> and your right index finger on <strong>J</strong>. These keys usually have small raised bumps.</p><ul><li>Left pinky: A, Q, Z, Shift, Caps</li><li>Left ring: S, W, X</li><li>Left middle: D, E, C</li><li>Left index: F, G, R, T, V, B</li><li>Right index: H, J, Y, U, N, M</li><li>Right middle: K, I, comma</li><li>Right ring: L, O, period</li><li>Right pinky: semicolon, P, slash, Shift</li></ul>", "easy", 3, 6, "a s d f g h j k l ; a s d f g h j k l ;"),
    ("Home Row Practice", "home-row-practice", "Build muscle memory on the eight home row keys.", "<h2>Home row drills</h2><p>Return every finger to A S D F and J K L ; after each keystroke. Move deliberately rather than rushing.</p><p>Practice short combinations such as <code>asdf</code>, <code>jkl;</code>, <code>fj</code>, and <code>dk</code> until they feel effortless.</p>", "easy", 4, 5, "asdf jkl; asdf jkl; fjdk sl;a dfjk kjfd asdf jkl; fjdk sl;a"),
    ("Left-Hand Practice", "left-hand-practice", "Strengthen the left hand across all rows.", "<h2>Left-hand reach</h2><p>Use your left fingers for A S D F, Q W E R T, and Z X C V B. Keep your right hand resting on the home row while you practice.</p><p>Focus on clean reaches from the home row and return immediately after each key.</p>", "easy", 5, 5, "a s d f q w e r z x c v a s d f q w e r z x c v"),
    ("Right-Hand Practice", "right-hand-practice", "Strengthen the right hand across all rows.", "<h2>Right-hand reach</h2><p>Use your right fingers for J K L ;, Y U I O P, and N M comma period slash. Keep your left hand anchored on A S D F.</p><p>Practice smooth, balanced strikes without tensing your wrist.</p>", "easy", 6, 5, "j k l ; y u i o p n m , . / j k l ; y u i o p"),
    ("Upper-Row Practice", "upper-row-practice", "Reach comfortably to the number and top letter rows.", "<h2>Upper row technique</h2><p>Move fingers from the home row to the top row and return immediately. Reach upward rather than shifting your whole hand.</p><p>Numbers are typed with the same fingers that reach the corresponding top-row letters.</p>", "medium", 7, 6, "q w e r t y u i o p 1 2 3 4 5 6 7 8 9 0"),
    ("Lower-Row Practice", "lower-row-practice", "Master the bottom letter row and common punctuation.", "<h2>Lower row technique</h2><p>The bottom row includes Z X C V B N M and the comma, period, and slash keys. Curve fingers gently downward from the home row.</p><p>Spend extra time on C, V, B, N, and M to build accuracy.</p>", "medium", 8, 6, "z x c v b n m , . / z x c v b n m , . /"),
    ("Touch Typing", "touch-typing", "Train your eyes to stay on the screen and build flow.", "<h2>Looking at the screen</h2><p>Cover your hands or lower your gaze intentionally during drills. Trust your fingers and use the highlight in the typing area to catch errors.</p><h2>Rhythm</h2><p>Type at an even pace rather than in bursts. Steady rhythm usually produces both higher accuracy and better consistency.</p>", "medium", 9, 7, "practice steady rhythm keep your eyes on the screen and trust your fingers"),
    ("Speed Improvement Techniques", "speed-improvement-techniques", "Practical methods to raise WPM safely and sustainably.", "<h2>How to get faster</h2><ul><li>Warm up for two minutes before measuring speed.</li><li>Practice your weakest keys and punctuation regularly.</li><li>Keep accuracy above 95% before increasing pace.</li><li>Review your error patterns after each test.</li><li>Use short daily sessions instead of rare long sessions.</li></ul><p>Consistency beats intensity: ten focused minutes every day will outperform one occasional hour.</p>", "hard", 10, 6, "accuracy creates speed steady practice builds confidence and consistency"),
]

ACHIEVEMENTS = [
    ("first_test", "First Test", "Complete your first typing test.", "fa-flag-checkered", "milestone", 15, "special", "first_test"),
    ("wpm_30", "30 WPM", "Reach 30 WPM in a valid test.", "fa-gauge", "speed", 20, "wpm", "30"),
    ("wpm_50", "50 WPM", "Reach 50 WPM in a valid test.", "fa-gauge-high", "speed", 30, "wpm", "50"),
    ("wpm_75", "75 WPM", "Reach 75 WPM in a valid test.", "fa-bolt", "speed", 50, "wpm", "75"),
    ("wpm_100", "100 WPM", "Reach 100 WPM in a valid test.", "fa-rocket", "speed", 80, "wpm", "100"),
    ("accuracy_master", "Accuracy Master", "Achieve 98% accuracy or higher.", "fa-bullseye", "accuracy", 40, "accuracy", "98"),
    ("tests_10", "10 Tests Completed", "Complete 10 valid tests.", "fa-list-check", "milestone", 25, "tests_completed", "10"),
    ("tests_100", "100 Tests Completed", "Complete 100 valid tests.", "fa-medal", "milestone", 100, "tests_completed", "100"),
    ("streak_7", "7-Day Streak", "Practice 7 days in a row.", "fa-fire", "streak", 60, "streak", "7"),
    ("streak_30", "30-Day Streak", "Practice 30 days in a row.", "fa-fire-flame-curved", "streak", 200, "streak", "30"),
    ("hard_master", "Hard Level Master", "Average 45+ WPM with 93%+ accuracy over 10 Hard tests.", "fa-star", "mastery", 75, "difficulty_master", "hard"),
    ("very_hard_master", "Very Hard Level Master", "Average 40+ WPM with 92%+ accuracy over 10 Very Hard tests.", "fa-crown", "mastery", 120, "difficulty_master", "very_hard"),
]

EXERCISES = [
    ("Home Row Drill", "beginner", "easy", "asdf jkl; asdf jkl; fj dk sl a; fjdk sl;a dfjk kjfd asdf jkl;"),
    ("Common Words", "words", "easy", "the and for with that this have from they know will your good time work"),
    ("Everyday Sentences", "sentence", "easy", "I wake up early. The sun is bright. My friend is kind. We read every day."),
    ("Numbers Practice", "numbers", "medium", "12 345 6789 01 42 87 93 105 246 802 1397 4502 6780 1923 8456"),
    ("Punctuation Practice", "punctuation", "medium", "Hello, world! Did you finish? Yes: it's done; please check (again)."),
    ("Special Characters", "special", "hard", "user_name@domain.com #tag [item] {value} <key> $price %rate &more *note"),
    ("Code-Like Drill", "code", "hard", "def calculate(value): return value * 2 if value > 0 else 0"),
    ("Advanced Vocabulary", "paragraph", "very_hard", "Although technological innovation accelerates organizational transformation, its long-term effectiveness depends on strategic implementation, interdisciplinary collaboration, and the continuous evaluation of measurable outcomes."),
]


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()
        added_passages = 0
        for title, text, cat in EASY:
            if not TypingPassage.query.filter_by(title=title, difficulty="easy", language="english").first():
                db.session.add(make_passage(title, text, "easy", "english", cat)); added_passages += 1
        for title, text, cat in MEDIUM:
            if not TypingPassage.query.filter_by(title=title, difficulty="medium", language="english").first():
                db.session.add(make_passage(title, text, "medium", "english", cat)); added_passages += 1
        for title, text, cat in HARD:
            if not TypingPassage.query.filter_by(title=title, difficulty="hard", language="english").first():
                db.session.add(make_passage(title, text, "hard", "english", cat)); added_passages += 1
        for title, text, cat in VERY_HARD:
            if not TypingPassage.query.filter_by(title=title, difficulty="very_hard", language="english").first():
                db.session.add(make_passage(title, text, "very_hard", "english", cat)); added_passages += 1

        added_lessons = 0
        for title, slug, desc, content, diff, order, mins, practice in LESSONS:
            if not Lesson.query.filter_by(slug=slug).first():
                db.session.add(Lesson(title=title, slug=slug, description=desc, content=content,
                                      difficulty=diff, order_index=order, estimated_minutes=mins,
                                      practice_text=practice, is_published=True))
                added_lessons += 1

        added_achievements = 0
        for code, name, desc, icon, cat, xp, ct, cv in ACHIEVEMENTS:
            if not Achievement.query.filter_by(code=code).first():
                db.session.add(Achievement(code=code, name=name, description=desc, icon=icon,
                                           category=cat, xp_points=xp, condition_type=ct, condition_value=cv))
                added_achievements += 1

        added_exercises = 0
        for title, cat, diff, content in EXERCISES:
            if not PracticeExercise.query.filter_by(title=title).first():
                db.session.add(PracticeExercise(title=title, category=cat, difficulty=diff,
                                                language="english", content=content, is_active=True))
                added_exercises += 1

        today = date.today()
        if not DailyChallenge.query.filter_by(challenge_date=today).first():
            p = TypingPassage.query.filter_by(difficulty="medium", language="english", is_active=True).first()
            db.session.add(DailyChallenge(
                challenge_date=today,
                title=f"Daily Challenge - {today.strftime('%b %d, %Y')}",
                passage_id=p.id if p else None,
                difficulty=p.difficulty if p else "medium",
                target_wpm=45,
                target_accuracy=95.0,
                duration_seconds=60,
                is_active=True,
            ))

        db.session.commit()
        print(f"Seed complete: +{added_passages} passages, +{added_lessons} lessons, +{added_achievements} achievements, +{added_exercises} exercises.")


if __name__ == "__main__":
    seed()
