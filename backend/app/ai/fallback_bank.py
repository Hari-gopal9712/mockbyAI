from typing import Any, Dict, List, Optional


FALLBACK_QUESTIONS: List[Dict[str, Any]] = [
    # Java Developer
    {
        "roles": ["Java Developer", "Software Engineer", "Full Stack Developer"],
        "interview_types": ["Technical", "Mixed"],
        "difficulty": "Easy",
        "topic": "Java Core",
        "question_type": "conceptual",
        "question_text": "What is the difference between JDK, JRE, and JVM, and how does bytecode enable platform independence?",
        "expected_keywords": ["bytecode", "jvm", "jre", "jdk", "compiler", "runtime", "platform"],
        "ideal_answer": (
            "The JVM executes compiled Java bytecode on a specific OS/hardware, providing platform independence. "
            "The JRE packages the JVM together with standard class libraries needed to run Java programs. "
            "The JDK includes the JRE plus development tools such as javac, debugger, and jdb to build applications."
        ),
        "follow_up": "How does the Just-In-Time (JIT) compiler inside the JVM improve runtime performance?",
    },
    {
        "roles": ["Java Developer", "Software Engineer"],
        "interview_types": ["Technical", "Mixed"],
        "difficulty": "Medium",
        "topic": "Java Collections",
        "question_type": "conceptual",
        "question_text": "How does HashMap work internally in Java, and why should equals() and hashCode() remain consistent?",
        "expected_keywords": ["bucket", "hash", "equals", "hashcode", "collision", "tree", "linked"],
        "ideal_answer": (
            "HashMap stores entries in an array of buckets indexed by a processed hash of the key's hashCode(). "
            "Collisions are handled using linked lists or balanced red-black trees once a bucket exceeds a threshold. "
            "If equals() and hashCode() are inconsistent, equal keys may land in different buckets and lookups will fail."
        ),
        "follow_up": "What happens when a HashMap exceeds its load factor threshold during resizing?",
    },
    {
        "roles": ["Java Developer", "Software Engineer"],
        "interview_types": ["Technical", "Mixed"],
        "difficulty": "Hard",
        "topic": "Concurrency",
        "question_type": "conceptual",
        "question_text": "Compare synchronized blocks, ReentrantLock, and ConcurrentHashMap for thread-safe state management in Java.",
        "expected_keywords": ["lock", "thread", "deadlock", "trylock", "cas", "volatile", "contention"],
        "ideal_answer": (
            "synchronized provides implicit monitor locking with automatic release on block exit. "
            "ReentrantLock adds explicit lock control such as tryLock with timeouts, fairness, and interruptible locking. "
            "ConcurrentHashMap minimizes contention using CAS operations and fine-grained bucket synchronization."
        ),
        "follow_up": "How would you diagnose and prevent a thread deadlock in a production Java service?",
    },
    # Python Developer
    {
        "roles": ["Python Developer", "Software Engineer", "Data Analyst", "Full Stack Developer"],
        "interview_types": ["Technical", "Mixed"],
        "difficulty": "Easy",
        "topic": "Python Core",
        "question_type": "conceptual",
        "question_text": "What is the difference between a list and a tuple in Python, and when would you choose each?",
        "expected_keywords": ["mutable", "immutable", "hashable", "memory", "performance", "dictionary"],
        "ideal_answer": (
            "Lists are mutable sequences suitable for dynamic collections that change over time. "
            "Tuples are immutable sequences, typically more memory-efficient, and can serve as dictionary keys or set elements when their items are hashable."
        ),
        "follow_up": "What happens if a tuple contains a mutable object like a list—is the tuple still hashable?",
    },
    {
        "roles": ["Python Developer", "Software Engineer"],
        "interview_types": ["Technical", "Mixed"],
        "difficulty": "Medium",
        "topic": "Python Internals",
        "question_type": "conceptual",
        "question_text": "Explain the Python Global Interpreter Lock (GIL) and how you handle CPU-bound vs I/O-bound concurrency.",
        "expected_keywords": ["gil", "thread", "multiprocessing", "asyncio", "cpu", "io", "process"],
        "ideal_answer": (
            "In CPython, the GIL ensures only one thread executes Python bytecode at a time. "
            "Threading or asyncio works well for I/O-bound workloads because threads release the GIL while waiting on I/O, "
            "whereas CPU-bound tasks should use multiprocessing or native extensions to leverage multiple cores."
        ),
        "follow_up": "How do Python generators and yield reduce memory consumption compared to returning a list?",
    },
    {
        "roles": ["Python Developer", "Full Stack Developer", "Software Engineer"],
        "interview_types": ["Technical", "Mixed"],
        "difficulty": "Hard",
        "topic": "Backend Architecture",
        "question_type": "conceptual",
        "question_text": "How do decorators and context managers work under the hood in Python, and where are they best applied in APIs?",
        "expected_keywords": ["wrapper", "closure", "__enter__", "__exit__", "with", "resource", "functools"],
        "ideal_answer": (
            "Decorators are higher-order callables that wrap functions or classes to add cross-cutting behavior like auth, logging, or caching while preserving metadata with functools.wraps. "
            "Context managers implement __enter__ and __exit__ (or @contextmanager) to guarantee resource cleanup such as DB sessions or file handles."
        ),
        "follow_up": "How does FastAPI's dependency injection with yield manage database session lifecycles?",
    },
    # SQL & Data Analyst
    {
        "roles": ["SQL Developer", "Data Analyst", "Full Stack Developer", "Software Engineer"],
        "interview_types": ["SQL", "Technical", "Mixed"],
        "difficulty": "Easy",
        "topic": "SQL Joins",
        "question_type": "sql",
        "question_text": "Explain the difference between INNER JOIN, LEFT JOIN, and a subquery, and when NULL values affect join results.",
        "expected_keywords": ["inner", "left", "null", "matching", "unmatched", "rows", "where"],
        "ideal_answer": (
            "INNER JOIN returns only rows with matching keys in both tables. "
            "LEFT JOIN preserves all rows from the left table and fills unmatched right-table columns with NULL. "
            "Filtering on a right-table column in the WHERE clause after a LEFT JOIN can accidentally turn it into an INNER JOIN."
        ),
        "follow_up": "What is the difference between WHERE and HAVING in SQL aggregation queries?",
    },
    {
        "roles": ["SQL Developer", "Data Analyst", "Software Engineer"],
        "interview_types": ["SQL", "Technical", "Mixed"],
        "difficulty": "Medium",
        "topic": "SQL Window Functions",
        "question_type": "sql",
        "question_text": "Compare ROW_NUMBER(), RANK(), and DENSE_RANK() in SQL, and give a real use case for each.",
        "expected_keywords": ["partition", "order", "tie", "gap", "window", "over", "duplicate"],
        "ideal_answer": (
            "All three assign numbers across partitions ordered by OVER (PARTITION BY ... ORDER BY ...). "
            "ROW_NUMBER assigns unique sequential numbers even on ties. RANK assigns the same rank to ties and leaves gaps, "
            "whereas DENSE_RANK assigns the same rank to ties without gaps."
        ),
        "follow_up": "How would you find the second highest salary per department using a CTE and window function?",
    },
    {
        "roles": ["SQL Developer", "Data Analyst"],
        "interview_types": ["SQL", "Technical", "Mixed"],
        "difficulty": "Hard",
        "topic": "Query Optimization",
        "question_type": "sql",
        "question_text": "How do B-Tree composite indexes work in MySQL, and why does column order in the index matter?",
        "expected_keywords": ["leftmost", "prefix", "b-tree", "cardinality", "explain", "scan", "selectivity"],
        "ideal_answer": (
            "B-Tree composite indexes sort entries lexicographically by the index columns from left to right. "
            "Because of the leftmost prefix rule, queries filtering on leading columns can use the index efficiently, "
            "while skipping leading columns often triggers full index or table scans. EXPLAIN reveals index usage."
        ),
        "follow_up": "What trade-offs do extra indexes introduce for INSERT, UPDATE, and DELETE throughput?",
    },
    # Full Stack / Web
    {
        "roles": ["Full Stack Developer", "Software Engineer"],
        "interview_types": ["Technical", "Mixed"],
        "difficulty": "Medium",
        "topic": "Web Security & REST",
        "question_type": "conceptual",
        "question_text": "Explain how JWT authentication works in a React + FastAPI application and what security risks must be mitigated.",
        "expected_keywords": ["stateless", "signature", "expiration", "xss", "https", "secret", "refresh"],
        "ideal_answer": (
            "After verifying credentials, the backend signs a short-lived JWT containing user claims and verifies the signature on protected endpoints. "
            "Key mitigations include HTTPS, short token lifetimes, strong signing secrets, proper authorization/ownership checks, and XSS protection."
        ),
        "follow_up": "Why is checking only authentication insufficient without object-level ownership validation?",
    },
    # HR / Behavioral
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["HR", "Mixed"],
        "difficulty": "Easy",
        "topic": "Behavioral & Ownership",
        "question_type": "hr",
        "question_text": "Tell me about a challenging bug or project obstacle you solved recently. What was your approach and what did you learn?",
        "expected_keywords": ["situation", "action", "result", "debug", "root", "cause", "learned", "team"],
        "ideal_answer": (
            "A strong answer uses the STAR structure: clearly stating the context and problem, describing the systematic debugging or steps you personally took, "
            "quantifying the outcome, and sharing a concrete engineering lesson applied afterward."
        ),
        "follow_up": "If you encountered that same situation again, what would you do differently from day one?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["HR", "Mixed"],
        "difficulty": "Medium",
        "topic": "Collaboration & Conflict",
        "question_type": "hr",
        "question_text": "Describe a time you disagreed with a teammate or reviewer on a technical approach. How did you resolve it?",
        "expected_keywords": ["trade-off", "data", "listen", "compromise", "feedback", "outcome", "respect"],
        "ideal_answer": (
            "Demonstrate respectful listening, focusing the discussion on objective trade-offs (performance, maintainability, deadlines) rather than ego, "
            "aligning on a measurable decision or prototype, and supporting the agreed outcome."
        ),
        "follow_up": "How do you prioritize tasks when multiple urgent bugs and feature deadlines collide?",
    },
    # Coding Questions
    {
        "roles": ["Java Developer", "Python Developer", "Full Stack Developer", "Software Engineer", "Data Analyst"],
        "interview_types": ["Coding", "Mixed"],
        "difficulty": "Easy",
        "topic": "Arrays & Hashing",
        "question_type": "coding",
        "question_text": "Two Sum Indices: Given space-separated integers on line 1 and a target integer on line 2, print the 0-based indices of the two numbers that add up to target (separated by a space).",
        "expected_keywords": ["hash", "map", "dict", "complement", "o(n)", "time", "space"],
        "ideal_answer": (
            "Use a hash map storing value -> index while scanning once. For each number x, check if (target - x) already exists in the map. "
            "This achieves O(n) time and O(n) space instead of O(n^2) nested loops."
        ),
        "coding_metadata": {
            "title": "Two Sum Indices",
            "language_options": ["python", "java"],
            "constraints": [
                "2 <= array length <= 10^4",
                "Exactly one valid pair exists",
                "Target O(n) time complexity",
            ],
            "examples": [
                {"input": "2 7 11 15\n9", "output": "0 1", "explanation": "nums[0] + nums[1] = 2 + 7 = 9"},
                {"input": "3 2 4\n6", "output": "1 2"},
            ],
            "starter_code": {
                "python": (
                    "import sys\n\n"
                    "def solve():\n"
                    "    lines = sys.stdin.read().strip().splitlines()\n"
                    "    nums = list(map(int, lines[0].split()))\n"
                    "    target = int(lines[1])\n"
                    "    # Write your O(n) solution and print two indices\n"
                    "    seen = {}\n"
                    "    for i, num in enumerate(nums):\n"
                    "        comp = target - num\n"
                    "        if comp in seen:\n"
                    "            print(f\"{seen[comp]} {i}\")\n"
                    "            return\n"
                    "        seen[num] = i\n\n"
                    "if __name__ == '__main__':\n"
                    "    solve()\n"
                ),
                "java": (
                    "import java.util.*;\n\n"
                    "public class Main {\n"
                    "    public static void main(String[] args) {\n"
                    "        Scanner sc = new Scanner(System.in);\n"
                    "        String[] parts = sc.nextLine().trim().split(\"\\\\s+\");\n"
                    "        int target = Integer.parseInt(sc.nextLine().trim());\n"
                    "        Map<Integer, Integer> seen = new HashMap<>();\n"
                    "        for (int i = 0; i < parts.length; i++) {\n"
                    "            int num = Integer.parseInt(parts[i]);\n"
                    "            int comp = target - num;\n"
                    "            if (seen.containsKey(comp)) {\n"
                    "                System.out.println(seen.get(comp) + \" \" + i);\n"
                    "                return;\n"
                    "            }\n"
                    "            seen.put(num, i);\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                ),
            },
            "test_cases": [
                {"input": "2 7 11 15\n9", "expected_output": "0 1"},
                {"input": "3 2 4\n6", "expected_output": "1 2"},
                {"input": "3 3\n6", "expected_output": "0 1"},
            ],
        },
        "follow_up": "How would your solution change if the input array were already sorted and O(1) extra space was required?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Full Stack Developer", "Software Engineer"],
        "interview_types": ["Coding", "Mixed"],
        "difficulty": "Medium",
        "topic": "Strings & Stacks",
        "question_type": "coding",
        "question_text": "Valid Parentheses: Given a string containing (), {}, and [], print 'true' if the brackets are balanced and properly nested, otherwise 'false'.",
        "expected_keywords": ["stack", "push", "pop", "matching", "o(n)", "empty"],
        "ideal_answer": (
            "Push opening brackets onto a stack. On each closing bracket, verify the stack is non-empty and the top matches the opening pair. "
            "At the end, the stack must be empty. Time complexity is O(n) and space complexity is O(n)."
        ),
        "coding_metadata": {
            "title": "Valid Parentheses",
            "language_options": ["python", "java"],
            "constraints": [
                "1 <= s.length <= 10^4",
                "Characters are from ()[]{}",
            ],
            "examples": [
                {"input": "({[]})", "output": "true"},
                {"input": "([)]", "output": "false"},
            ],
            "starter_code": {
                "python": (
                    "import sys\n\n"
                    "s = sys.stdin.read().strip()\n"
                    "# Print 'true' or 'false'\n"
                ),
                "java": (
                    "import java.util.*;\n\n"
                    "public class Main {\n"
                    "    public static void main(String[] args) {\n"
                    "        Scanner sc = new Scanner(System.in);\n"
                    "        String s = sc.hasNextLine() ? sc.nextLine().trim() : \"\";\n"
                    "        // Print true or false\n"
                    "    }\n"
                    "}\n"
                ),
            },
            "test_cases": [
                {"input": "({[]})", "expected_output": "true"},
                {"input": "([)]", "expected_output": "false"},
                {"input": "((()))", "expected_output": "true"},
                {"input": "(]", "expected_output": "false"},
            ],
        },
        "follow_up": "What is the worst-case space complexity of your stack approach?",
    },
    # Communication & Fresher Campus / HR Questions
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Communication", "Fresher Campus", "HR", "Mixed"],
        "difficulty": "Easy",
        "topic": "Self-Introduction & Clarity",
        "question_type": "communication",
        "question_text": "Tell me about yourself as a fresher—highlight your education, one hands-on project, and why this role excites you in under 90 seconds.",
        "expected_keywords": ["project", "skills", "built", "learned", "role", "excited", "degree"],
        "ideal_answer": (
            "Structure your introduction in Present–Past–Future order: briefly state your degree/specialization, "
            "highlight one concrete project you built (mentioning the tech stack and measurable outcome), "
            "and connect your skills to why you want to grow in this specific role."
        ),
        "follow_up": "Out of everything you mentioned, which project or skill took the longest to master and why?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Communication", "Fresher Campus"],
        "difficulty": "Easy",
        "topic": "Simplifying Technical Concepts",
        "question_type": "communication",
        "question_text": "Explain what an API or database index is to a non-technical teammate or client using a simple everyday analogy.",
        "expected_keywords": ["analogy", "example", "request", "response", "fast", "lookup", "simple"],
        "ideal_answer": (
            "Use a relatable analogy without jargon—for example, comparing an API to a restaurant waiter taking orders between the customer and kitchen, "
            "or a database index to a book's index page that lets you jump straight to the right chapter instead of scanning every page."
        ),
        "follow_up": "When explaining this to a product manager, how would you summarize the business benefit in one sentence?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Communication", "Fresher Campus", "HR"],
        "difficulty": "Easy",
        "topic": "Handling Uncertainty Professionally",
        "question_type": "communication",
        "question_text": "Suppose an interviewer asks you a technical question you do not know the answer to. How would you respond honestly and professionally?",
        "expected_keywords": ["honest", "admit", "reason", "approach", "learn", "guess", "clarify"],
        "ideal_answer": (
            "Never bluff or invent facts. Acknowledge clearly what you do not know, share any related fundamentals you do know, "
            "walk through how you would reason about or look up the answer, and express openness to learning."
        ),
        "follow_up": "Can you give an example of a topic you recently realized you needed to re-learn from scratch?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Communication", "HR", "Fresher Campus"],
        "difficulty": "Medium",
        "topic": "Workplace Communication & Ambiguity",
        "question_type": "communication",
        "question_text": "Your manager assigns you a task with unclear requirements and a tight deadline. How do you communicate and proceed?",
        "expected_keywords": ["clarify", "questions", "assumptions", "priority", "update", "deadline", "confirm"],
        "ideal_answer": (
            "List specific clarifying questions upfront, state your working assumptions in writing, confirm the highest-priority deliverable first, "
            "and send a brief progress check-in early so surprises are caught before the deadline."
        ),
        "follow_up": "How do you decide between asking a teammate right away versus researching on your own first?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Communication", "HR"],
        "difficulty": "Medium",
        "topic": "Active Listening & Stakeholder Alignment",
        "question_type": "communication",
        "question_text": "Describe how you ensure everyone in a team or group project actually understood the plan after a meeting.",
        "expected_keywords": ["summarize", "action", "owner", "deadline", "confirm", "written", "listen"],
        "ideal_answer": (
            "Practice active listening by paraphrasing key decisions back during the call, confirming action items with clear owners and dates, "
            "and posting a concise written summary afterward so misunderstandings surface immediately."
        ),
        "follow_up": "What do you do if a teammate stays silent during discussions and later misses a deliverable?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Communication", "HR"],
        "difficulty": "Hard",
        "topic": "Transparency & Escalation",
        "question_type": "communication",
        "question_text": "You discover a bug or mistake right before a demo or submission that will delay your team. How do you communicate this to your lead?",
        "expected_keywords": ["early", "impact", "root", "solution", "options", "transparent", "timeline"],
        "ideal_answer": (
            "Communicate early and transparently without making excuses: state what happened, quantify the exact impact on the demo, "
            "present one or two realistic mitigation options with revised timing, and own the fix."
        ),
        "follow_up": "How do you rebuild trust with your team after a missed deadline or regression?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Fresher Campus", "HR", "Mixed"],
        "difficulty": "Easy",
        "topic": "Academic / Personal Project Ownership",
        "question_type": "fresher",
        "question_text": "Walk me through your main academic or personal project: what problem did it solve, what was YOUR specific contribution, and what would you improve now?",
        "expected_keywords": ["problem", "contribution", "architecture", "database", "challenge", "improve", "result"],
        "ideal_answer": (
            "Explain the user problem in two sentences, isolate your individual contribution (rather than saying 'we did everything'), "
            "describe one technical challenge you solved, and name a concrete improvement you would make today such as tests, indexing, or error handling."
        ),
        "follow_up": "If user traffic on that project grew 10x tomorrow, which part would break first?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Fresher Campus", "HR"],
        "difficulty": "Easy",
        "topic": "Strengths, Growth Areas & Role Fit",
        "question_type": "fresher",
        "question_text": "Why should we hire you as a fresher, and what is one real skill gap you are actively working to improve?",
        "expected_keywords": ["foundation", "learn", "project", "gap", "practice", "action", "contribute"],
        "ideal_answer": (
            "Connect your core fundamentals and project execution speed to the role's needs, then share an authentic skill gap "
            "(avoiding clichés like 'I work too hard') along with the concrete steps you are taking to close it."
        ),
        "follow_up": "What habits help you pick up an unfamiliar language or framework quickly?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Fresher Campus", "HR", "Communication"],
        "difficulty": "Medium",
        "topic": "Receiving Feedback & Growth Mindset",
        "question_type": "fresher",
        "question_text": "Tell me about a time a mentor, professor, or teammate gave you tough feedback. How did you react and what changed afterward?",
        "expected_keywords": ["situation", "feedback", "listen", "action", "improved", "result", "learned"],
        "ideal_answer": (
            "Use the STAR framework: describe the context briefly, show that you listened without becoming defensive, "
            "explain the exact change you made in your work, and highlight the improved outcome."
        ),
        "follow_up": "How do you ask for feedback proactively before a final review?",
    },
    {
        "roles": ["Java Developer", "Python Developer", "Data Analyst", "Full Stack Developer", "SQL Developer", "Software Engineer"],
        "interview_types": ["Fresher Campus", "Technical", "Mixed"],
        "difficulty": "Easy",
        "topic": "Fresher CS Fundamentals (OOP & HTTP)",
        "question_type": "fresher",
        "question_text": "As a fresher, explain the four pillars of OOP with a real software example, or walk through what happens when you click a link in a browser.",
        "expected_keywords": ["encapsulation", "inheritance", "polymorphism", "abstraction", "dns", "http", "server"],
        "ideal_answer": (
            "For OOP: explain encapsulation (bundling & protecting state), abstraction (hiding complexity behind interfaces), "
            "inheritance (reusing/extending behavior), and polymorphism (same interface, different implementations) using a clean example like PaymentMethod. "
            "For HTTP: DNS lookup, TCP/TLS handshake, HTTP request to server, response rendering."
        ),
        "follow_up": "Why is composition often preferred over deep inheritance hierarchies?",
    },
]


def find_matching_bank_item(question_text: str) -> Optional[Dict[str, Any]]:
    q_lower = question_text.strip().lower()
    for item in FALLBACK_QUESTIONS:
        if item["question_text"].strip().lower() == q_lower:
            return item
    return None
