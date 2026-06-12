from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.courses.models import LevelTest, LevelTestQuestion, Module, Task, Topic, TopicLevelContent


LEVELS = ("beginner", "intermediate", "advanced")

LEVEL_LABELS = {
    "beginner": "Boshlang'ich",
    "intermediate": "O'rta",
    "advanced": "Yuqori",
}

LEVEL_CODES = {
    "beginner": "BEG",
    "intermediate": "MID",
    "advanced": "ADV",
}

LEVEL_DESCRIPTIONS = {
    "beginner": {
        "goal": "asosiy atamalarni tushunish, oddiy kodni o'qish va mavzuni kundalik dasturlash vazifalarida taniy olish",
        "depth": "Bu darajada nazariya sodda tilda beriladi, sintaksisning eng zarur qismi ko'rsatiladi va xatolarni ko'rish odati shakllantiriladi.",
        "practice": "Talaba tayyor misollarni ishga tushirib ko'radi, qiymatlarni almashtiradi va natija qanday o'zgarishini izohlaydi.",
    },
    "intermediate": {
        "goal": "mavzuni mustaqil masala yechishda qo'llash, bir nechta konstruksiyani birlashtirish va kodni izchil tuzish",
        "depth": "Bu darajada sintaksis bilan birga sabab-natija aloqasi, kod oqimi, tip xavfsizligi va oddiy loyihaviy qarorlar tushuntiriladi.",
        "practice": "Talaba kiritish, hisoblash, tekshirish va chiqarish bosqichlarini o'zi loyihalaydi, test holatlari bilan fikrini tekshiradi.",
    },
    "advanced": {
        "goal": "mavzuni barqaror, o'qiladigan va kengaytirish mumkin bo'lgan kod yozishda ishlatish",
        "depth": "Bu darajada chekka holatlar, samaradorlik, xotira modeli, API tanlovi va real loyihalarda uchraydigan nozik qarorlar ko'rib chiqiladi.",
        "practice": "Talaba kodni refaktor qiladi, alternativ yechimlarni solishtiradi va nima uchun bitta yondashuv boshqasidan to'g'riroq ekanini asoslaydi.",
    },
}

TOPICS = [
    {
        "number": 1,
        "title": "Dasturlash tillari",
        "focus": "dasturlash tili, kompilyator, interpretator, algoritm va dastur tushunchalari",
        "key_points": ["algoritm", "sintaksis", "semantika", "kompilyatsiya", "platforma"],
        "examples": ["C#, Java, Python va JavaScript tillarining qo'llanish sohalari", "konsol dastur orqali foydalanuvchi bilan muloqot"],
        "pitfalls": ["tilni faqat buyruqlar ro'yxati deb qabul qilish", "platforma va dasturlash tilini aralashtirib yuborish"],
        "code": """using System;

class Program
{
    static void Main()
    {
        Console.WriteLine("Dasturlash tili algoritmni kompyuter tushunadigan shaklga o'tkazadi.");
    }
}""",
    },
    {
        "number": 2,
        "title": "C# va .NET Core platformasi. C# dasturlash tilining tuzilishi",
        "focus": "C# tili, .NET runtime, SDK, loyiha tuzilmasi va Main metodining vazifasi",
        "key_points": ["SDK", "runtime", "namespace", "class", "Main"],
        "examples": ["dotnet new console loyihasi", "Program.cs faylidagi kirish nuqtasi"],
        "pitfalls": ["C# va .NET ni bitta narsa deb o'ylash", "SDK o'rniga faqat runtime o'rnatish"],
        "code": """using System;

namespace CodersWar
{
    class Program
    {
        static void Main(string[] args)
        {
            Console.WriteLine(".NET Core C# dasturlarini ishga tushiradi.");
        }
    }
}""",
    },
    {
        "number": 3,
        "title": "C# tiliga kirish",
        "focus": "birinchi C# dasturi, Console klassi, kiritish-chiqarish va kodni ishga tushirish jarayoni",
        "key_points": ["Console.WriteLine", "Console.ReadLine", "o'zgaruvchi", "ifoda", "kommentariya"],
        "examples": ["foydalanuvchi ismini o'qib salomlashish", "oddiy arifmetik hisoblash"],
        "pitfalls": ["nuqtali vergulni unutish", "string va sonni noto'g'ri qo'shish"],
        "code": """using System;

class Program
{
    static void Main()
    {
        string name = Console.ReadLine();
        Console.WriteLine($"Salom, {name}!");
    }
}""",
    },
    {
        "number": 4,
        "title": "C# tilining tashkil etuvchilari",
        "focus": "tokenlar, identifikatorlar, kalit so'zlar, literal, operator va bloklar",
        "key_points": ["identifikator", "kalit so'z", "literal", "blok", "scope"],
        "examples": ["to'g'ri nomlangan o'zgaruvchilar", "kod blokida e'lon qilingan qiymatning ko'rinish sohasi"],
        "pitfalls": ["kalit so'zni nom sifatida ishlatish", "scope chegarasidan tashqarida o'zgaruvchini chaqirish"],
        "code": """using System;

class Program
{
    static void Main()
    {
        int score = 95;
        bool passed = score >= 70;
        Console.WriteLine(passed);
    }
}""",
    },
    {
        "number": 5,
        "title": "Berilganlar turlari",
        "focus": "qiymat turlari, matn, mantiqiy qiymat, sonli turlar va tip tanlash mezonlari",
        "key_points": ["int", "double", "decimal", "bool", "string"],
        "examples": ["yosh uchun int", "narx uchun decimal", "ha/yo'q holati uchun bool"],
        "pitfalls": ["pul qiymatini double bilan hisoblash", "sonli tip chegarasini hisobga olmaslik"],
        "code": """using System;

class Program
{
    static void Main()
    {
        int age = 18;
        decimal price = 12500.50m;
        bool isActive = true;
        Console.WriteLine($"{age} {price} {isActive}");
    }
}""",
    },
    {
        "number": 6,
        "title": "C# tilining amallari",
        "focus": "arifmetik, taqqoslash, mantiqiy, inkrement/dekrement va biriktirish operatorlari",
        "key_points": ["arifmetik amal", "taqqoslash", "mantiqiy AND", "mantiqiy OR", "ustuvorlik"],
        "examples": ["ballni foizga aylantirish", "bir nechta shartni tekshirish"],
        "pitfalls": ["= va == ni aralashtirish", "operatorlar ustuvorligini qavs bilan aniqlashtirmaslik"],
        "code": """using System;

class Program
{
    static void Main()
    {
        int correct = 8;
        bool passed = correct >= 7 && correct <= 10;
        Console.WriteLine(passed);
    }
}""",
    },
    {
        "number": 7,
        "title": "Turni boshqa turga keltirish",
        "focus": "implicit, explicit, Parse, TryParse, Convert va ma'lumot yo'qotilishi",
        "key_points": ["implicit cast", "explicit cast", "Parse", "TryParse", "Convert"],
        "examples": ["Console.ReadLine natijasini int ga aylantirish", "double qiymatni int ga qisqartirish"],
        "pitfalls": ["noto'g'ri formatni Parse bilan tekshirmasdan aylantirish", "kasr qismini yo'qotishni sezmaslik"],
        "code": """using System;

class Program
{
    static void Main()
    {
        string input = Console.ReadLine();
        if (int.TryParse(input, out int number))
            Console.WriteLine(number * 2);
    }
}""",
    },
    {
        "number": 8,
        "title": "Shart operatorlari",
        "focus": "if, else if, else, switch va shartli operator orqali qaror qabul qilish",
        "key_points": ["if", "else", "else if", "switch", "ternary"],
        "examples": ["test natijasini o'tdi/o'tmadi deb baholash", "hafta kunini switch bilan chiqarish"],
        "pitfalls": ["murakkab shartlarni tartibsiz joylashtirish", "switch default holatini unutish"],
        "code": """using System;

class Program
{
    static void Main()
    {
        int score = int.Parse(Console.ReadLine());
        Console.WriteLine(score >= 70 ? "Passed" : "Try again");
    }
}""",
    },
    {
        "number": 9,
        "title": "Takrorlash operatorlari",
        "focus": "for, while, do-while, foreach, break, continue va sikl chegaralari",
        "key_points": ["for", "while", "do-while", "foreach", "break"],
        "examples": ["1 dan n gacha yig'indi", "ro'yxat elementlarini sanash"],
        "pitfalls": ["cheksiz sikl yozish", "indeks chegarasidan chiqib ketish"],
        "code": """using System;

class Program
{
    static void Main()
    {
        int n = int.Parse(Console.ReadLine());
        int sum = 0;
        for (int i = 1; i <= n; i++) sum += i;
        Console.WriteLine(sum);
    }
}""",
    },
    {
        "number": 10,
        "title": "Massivlar",
        "focus": "bir o'lchamli massiv, indeks, Length, elementlarni o'qish va yangilash",
        "key_points": ["array", "index", "Length", "foreach", "chegara"],
        "examples": ["ballar ro'yxatidan o'rtacha qiymat topish", "eng katta elementni aniqlash"],
        "pitfalls": ["0-index qoidasi yoddan chiqishi", "Length o'rniga oxirgi indeks deb o'ylash"],
        "code": """using System;
using System.Linq;

class Program
{
    static void Main()
    {
        int[] scores = Console.ReadLine().Split().Select(int.Parse).ToArray();
        Console.WriteLine(scores.Max());
    }
}""",
    },
    {
        "number": 11,
        "title": "Satrlar",
        "focus": "string, indekslash, Length, substring, qidirish, formatlash va immutability",
        "key_points": ["string", "Length", "Substring", "Contains", "interpolation"],
        "examples": ["matndan belgilar sonini topish", "ism-familiyani formatlash"],
        "pitfalls": ["string o'zgarmasligini hisobga olmaslik", "katta-kichik harf farqini unutish"],
        "code": """using System;

class Program
{
    static void Main()
    {
        string text = Console.ReadLine();
        Console.WriteLine(text.Trim().ToUpper());
    }
}""",
    },
    {
        "number": 12,
        "title": "Metodlar",
        "focus": "metod e'lon qilish, parametr, qaytariluvchi qiymat va kodni bo'laklash",
        "key_points": ["method", "parameter", "return", "void", "scope"],
        "examples": ["ikki son yig'indisini alohida metodda hisoblash", "tekshiruvni bool metodga ajratish"],
        "pitfalls": ["metod juda ko'p vazifa bajarishi", "return qiymatini ishlatmaslik"],
        "code": """using System;

class Program
{
    static int Add(int a, int b) => a + b;

    static void Main()
    {
        Console.WriteLine(Add(4, 6));
    }
}""",
    },
    {
        "number": 13,
        "title": "Metodning massivli parametrlari va params kalit so‘zi",
        "focus": "massiv parametr, params kalit so'zi, argumentlar soni o'zgaruvchan metodlar",
        "key_points": ["array parameter", "params", "argument", "overload", "summation"],
        "examples": ["istalgan sondagi qiymatlarning yig'indisi", "massivni metodga uzatish"],
        "pitfalls": ["params parametrini oxirgi parametr qilmaslik", "null massivni tekshirmaslik"],
        "code": """using System;

class Program
{
    static int Sum(params int[] numbers)
    {
        int total = 0;
        foreach (int number in numbers) total += number;
        return total;
    }

    static void Main()
    {
        Console.WriteLine(Sum(2, 4, 6));
    }
}""",
    },
    {
        "number": 14,
        "title": "Rekursiv va qayta yuklanuvchi metodlar",
        "focus": "rekursiya, base case, call stack va method overload tanlash qoidalari",
        "key_points": ["recursion", "base case", "call stack", "overload", "signature"],
        "examples": ["faktorialni rekursiv hisoblash", "int va double uchun alohida overload"],
        "pitfalls": ["base case yozmaslik", "o'xshash overloadlar bilan noaniqlik yaratish"],
        "code": """using System;

class Program
{
    static int Factorial(int n)
    {
        if (n <= 1) return 1;
        return n * Factorial(n - 1);
    }

    static void Main()
    {
        Console.WriteLine(Factorial(5));
    }
}""",
    },
    {
        "number": 15,
        "title": "Qiymatlar turlari va havola turlar",
        "focus": "stack, heap, value type, reference type, nusxalash va null bilan ishlash",
        "key_points": ["value type", "reference type", "stack", "heap", "null"],
        "examples": ["int nusxasi mustaqil o'zgarishi", "array havolasi orqali bir xil obyektga ta'sir qilish"],
        "pitfalls": ["havola nusxasini obyekt nusxasi deb o'ylash", "null tekshiruvini unutish"],
        "code": """using System;

class Program
{
    static void Main()
    {
        int a = 5;
        int b = a;
        b = 9;

        int[] x = { 1, 2 };
        int[] y = x;
        y[0] = 99;

        Console.WriteLine($"{a} {b} {x[0]}");
    }
}""",
    },
]


REAL_LESSON_CASES = {
    1: {
        "case": "Universitetdagi 'Dasturlashga kirish' kursi uchun talaba qaysi masalani C#, qaysisini Python yoki JavaScript bilan yechish qulayligini solishtiradi.",
        "beginner": "Masalan, birinchi haftada talaba algoritmni oddiy gap bilan yozadi: 'ismni o'qi, salomlash, natijani chiqar'. Keyin shu algoritm C# konsol dasturiga aylantiriladi.",
        "intermediate": "O'rta bosqichda bir xil algoritmni C# va Python sintaksisida solishtiring: qayerda tip oldindan yoziladi, qayerda interpretator ishlaydi, qayerda kompilyatsiya kerak bo'ladi.",
        "advanced": "Yuqori bosqichda til tanlash qarorini asoslang: desktop ilova, backend API, tez prototip va brauzer skripti uchun qaysi tilning ekotizimi mosroq ekanini jadvalga soling.",
        "mini_task": "3 ta real vaziyat yozing va har biri uchun mos dasturlash tilini sabab bilan tanlang.",
    },
    2: {
        "case": "FARDU o'quv laboratoriyasida yangi C# loyihasi ochiladi: `dotnet new console`, `Program.cs`, `.csproj` va `bin/obj` papkalari nima uchun kerakligi tushuntiriladi.",
        "beginner": "Talaba `dotnet --version` orqali SDK borligini tekshiradi, keyin konsolda birinchi loyihani ishga tushiradi.",
        "intermediate": "Loyiha tuzilmasida namespace, class va Main metodi vazifasini ajrating. `args` orqali dasturga tashqaridan qiymat berib ko'ring.",
        "advanced": "Build va run jarayonini farqlang: source kod, IL, runtime va JIT qanday ketma-ketlikda ishlashini oddiy diagramma ko'rinishida izohlang.",
        "mini_task": "Kichik console project yarating va `README`da qaysi fayl nima vazifa bajarishini yozing.",
    },
    3: {
        "case": "Talaba ro'yxatdan o'tish oynasining konsol prototipini yozadi: ism o'qiladi, yosh so'raladi va foydalanuvchiga mos xabar chiqariladi.",
        "beginner": "`Console.ReadLine()` har doim string qaytarishini ko'ring. Ismni o'qib, interpolatsiya orqali salomlashish xabarini chiqaring.",
        "intermediate": "Kiritilgan yoshni songa aylantirib, 18 dan katta-kichikligini tekshiring. Noto'g'ri input kelganda qanday muammo chiqishini muhokama qiling.",
        "advanced": "Konsol prototipida input validatsiya, xabarlarni metodga ajratish va foydalanuvchi tajribasini yaxshilashni ko'rsating.",
        "mini_task": "Ism, guruh va ballni o'qib, formatlangan talaba kartasini chiqaradigan dastur yozing.",
    },
    4: {
        "case": "Kod review jarayonida o'zgaruvchi nomlari, bloklar, scope va kalit so'zlardan noto'g'ri foydalanish tekshiriladi.",
        "beginner": "`int score = 95;` satrini tokenlarga ajrating: tip, identifikator, operator, literal va nuqtali vergul.",
        "intermediate": "Ichki blokda e'lon qilingan o'zgaruvchi tashqarida ko'rinmasligini kichik misolda sinab ko'ring.",
        "advanced": "Katta metodni o'qiladigan qilish uchun scope, nomlash va blok tartibini refaktor qiling. Nima uchun bu xatoni kamaytirishini izohlang.",
        "mini_task": "Yomon nomlangan 8-10 satr kodni o'qiladigan nomlar va bloklar bilan qayta yozing.",
    },
    5: {
        "case": "Online do'kon prototipida yosh, narx, chegirma, mavjudlik va mahsulot nomi uchun mos turlar tanlanadi.",
        "beginner": "Yosh uchun `int`, narx uchun `decimal`, aktiv holat uchun `bool`, mahsulot nomi uchun `string` ishlating.",
        "intermediate": "`double` va `decimal` farqini pul hisobida solishtiring. Kasrli natijalar nega aniq chiqmasligi mumkinligini ko'rsating.",
        "advanced": "Katta sonlar, nullable qiymatlar va tip chegaralari bilan ishlang. Noto'g'ri tip tanlash real tizimda qanday xato berishini tahlil qiling.",
        "mini_task": "Mahsulot kartasi uchun 5 ta field tanlang va har birining C# tipini sabab bilan yozing.",
    },
    6: {
        "case": "Test natijasini hisoblashda to'g'ri javoblar soni, foiz, o'tish sharti va bonus ball operatorlar orqali aniqlanadi.",
        "beginner": "Arifmetik operatorlar bilan `correct / total * 100` hisobini yozing va butun son bo'linishiga e'tibor bering.",
        "intermediate": "`&&` va `||` yordamida 'test o'tdi va deadline ichida topshirdi' kabi murakkab shartni yozing.",
        "advanced": "Operator ustuvorligi noaniq bo'lgan ifodani qavslar bilan aniqroq qiling va test holatlari bilan tekshiring.",
        "mini_task": "Ball, deadline va bonusga qarab yakuniy status chiqaradigan hisoblagich yozing.",
    },
    7: {
        "case": "Konsoldan kelgan satr qiymatlar talaba yoshi, balli yoki narxiga aylantiriladi; xato formatlar xavfsiz ushlanishi kerak.",
        "beginner": "`int.Parse` va `int.TryParse` farqini ko'ring. Noto'g'ri input kiritsangiz dastur qanday javob berishini solishtiring.",
        "intermediate": "`Convert.ToInt32`, explicit cast va kasr qismini yo'qotish holatlarini misollar bilan tahlil qiling.",
        "advanced": "Formadan kelgan ma'lumotlar uchun validatsiya funksiyasi yozing: bo'sh qiymat, noto'g'ri format va chegaradan tashqari sonni ajrating.",
        "mini_task": "String inputlarni xavfsiz integer ro'yxatiga aylantirib, yaroqsizlarini alohida sanaydigan dastur yozing.",
    },
    8: {
        "case": "Talabaning balliga qarab 'o'tdi', 'qayta topshiradi' yoki 'a'lo' statusi chiqariladi.",
        "beginner": "`if/else` bilan 70 dan yuqori ballni PASS, aks holda RETRY qilib chiqaring.",
        "intermediate": "`else if` va `switch` orqali 0-100 oralig'idagi baholarni A/B/C/D toifalarga ajrating.",
        "advanced": "Murakkab shartlarni alohida metodlarga ajrating: `IsValidScore`, `GetGrade`, `NeedsRetake`. Bu kodni o'qishni osonlashtiradi.",
        "mini_task": "Ball va qatnashuv foiziga qarab yakuniy ruxsat statusini chiqaradigan baholash moduli yozing.",
    },
    9: {
        "case": "15 haftalik o'quv jadvalida har hafta uchun mavzu nomi, topshiriq soni va yakuniy hisobot sikllar orqali chiqariladi.",
        "beginner": "`for` bilan 1 dan 15 gacha haftalarni chiqaring. Sikl boshlanishi, sharti va o'sishini ajrating.",
        "intermediate": "`while` bilan foydalanuvchi to'g'ri qiymat kiritmaguncha so'rashni davom ettiring.",
        "advanced": "Nested loop, `break`, `continue` va `foreach`ni kichik hisobot misolida ishlating. Cheksiz sikl xavfini alohida ko'rsating.",
        "mini_task": "Haftalar ro'yxati va har haftadagi ballardan o'rtacha progress chiqaradigan dastur yozing.",
    },
    10: {
        "case": "Guruhdagi talabalar ballari massivda saqlanadi, eng yuqori ball, o'rtacha va o'tganlar soni hisoblanadi.",
        "beginner": "Massiv indekslari 0 dan boshlanishini ko'rsating. `scores[0]` va `scores.Length` farqini tushuntiring.",
        "intermediate": "`for` va `foreach` bilan massivni aylanib, yig'indi va maksimumni toping.",
        "advanced": "Massivdagi chekka holatlar: bo'sh massiv, bitta element, manfiy qiymat va saralashdan oldingi tekshiruvlarni ko'rib chiqing.",
        "mini_task": "Ballar massividan minimum, maksimum va o'rtachani chiqaradigan tahlil dasturi yozing.",
    },
    11: {
        "case": "Login formasida username trim qilinadi, email ichida `@` borligi tekshiriladi va xabar formatlanadi.",
        "beginner": "`Trim`, `Length`, `ToUpper` va string interpolatsiyani oddiy inputlarda sinab ko'ring.",
        "intermediate": "`Contains`, `Substring`, `IndexOf` yordamida email yoki kod fragmentidan kerakli qismlarni ajrating.",
        "advanced": "String immutable ekanini tushuntiring. Ko'p marta qo'shishda `StringBuilder` qachon kerak bo'lishini misolda ko'rsating.",
        "mini_task": "Foydalanuvchi ismi va emailini normalizatsiya qilib, validatsiya xabari chiqaradigan dastur yozing.",
    },
    12: {
        "case": "Baholash tizimida ball hisoblash, grade chiqarish va xabar tayyorlash alohida metodlarga ajratiladi.",
        "beginner": "Parametr qabul qiladigan va natija qaytaradigan sodda metod yozing: `GetStatus(int score)`.",
        "intermediate": "Bir nechta metodni zanjir qilib ishlating: input validatsiya, hisoblash, formatlash.",
        "advanced": "Metodlarni kichik, nomi aniq va test qilish oson qilib loyihalang. Side effect va return qiymat farqini muhokama qiling.",
        "mini_task": "Talaba ballini qabul qilib, status, letter grade va izoh qaytaradigan metodlar to'plami yozing.",
    },
    13: {
        "case": "Metodga turli sondagi ballar yuboriladi; oddiy massiv parametri va `params` farqi ko'rsatiladi.",
        "beginner": "Metodga `int[] scores` yuborib, yig'indini qaytaring. Massiv metod ichida qanday o'qilishini ko'rsating.",
        "intermediate": "`params int[] scores` bilan chaqirishni qulaylashtiring: `Sum(80, 90, 75)`.",
        "advanced": "Massiv parametrini o'zgartirish caller tomondagi massivga ta'sir qilishi mumkinligini misolda ko'rsating.",
        "mini_task": "`Average(params int[] scores)` metodini yozing va 3 xil chaqirish usulida sinang.",
    },
    14: {
        "case": "Faktorial, Fibonacci va menyu buyruqlarini metod overloadlari orqali yechish orqali rekursiya va qayta yuklash ko'rsatiladi.",
        "beginner": "Rekursiyada base case nima ekanini faktorial misolida ko'rsating. Base case bo'lmasa nima bo'lishini tushuntiring.",
        "intermediate": "Overload qilingan metodlar bir xil nom bilan turli parametr qabul qilishini misol qiling.",
        "advanced": "Rekursiv yechimni siklli yechim bilan solishtiring: call stack, tezlik va xotira sarfini muhokama qiling.",
        "mini_task": "Faktorialni rekursiv va siklli usulda yozib, natijalarni solishtiradigan dastur tayyorlang.",
    },
    15: {
        "case": "Talaba profili obyektida reference type, ball qiymatida value type ishlatiladi; nusxalashda farq aniq ko'rinadi.",
        "beginner": "`int a = b` va `Student s2 = s1` kabi misollarda qiymat va havola farqini kuzating.",
        "intermediate": "Stack va heap tushunchasini rasmiy emas, oddiy model orqali izohlang: qiymat qayerda, obyektga havola qayerda turadi.",
        "advanced": "Mutable obyektni metodga yuborish, struct/class farqi va defensive copy kerak bo'ladigan holatlarni tahlil qiling.",
        "mini_task": "Class obyektini va int qiymatini metodga yuborib, qaysi biri o'zgarishini ko'rsatuvchi demo yozing.",
    },
}


def level_resources(topic, level):
    return [
        {
            "title": f"{topic['title']} - {LEVEL_LABELS[level]} konspekt",
            "url": "",
            "type": "lecture",
        },
        {
            "title": "Microsoft Learn: C# dokumentatsiyasi",
            "url": "https://learn.microsoft.com/dotnet/csharp/",
            "type": "reference",
        },
    ]


def lecture_text(topic, level):
    descriptor = LEVEL_DESCRIPTIONS[level]
    lesson_case = REAL_LESSON_CASES[topic["number"]]
    points = "\n".join(f"- {point}: real kodda qaysi vaziyatda ishlatilishini misol bilan ko'ring." for point in topic["key_points"])
    examples = "\n".join(f"- {example}." for example in topic["examples"])
    pitfalls = "\n".join(f"- {pitfall}." for pitfall in topic["pitfalls"])

    if level == "beginner":
        extra = (
            f"{lesson_case['beginner']} "
            "Boshlang'ich darajada kodni yodlash shart emas; avval input, hisoblash va output qismlarini ajratib ko'ring. "
            "Har bir satrdan keyin o'zingizga savol bering: bu satr qiymat yaratdimi, qaror qabul qildimi yoki natija chiqardimi?"
        )
    elif level == "intermediate":
        extra = (
            f"{lesson_case['intermediate']} "
            "O'rta darajada yechimni bir nechta bosqichga bo'ling: ma'lumotni o'qish, tekshirish, qayta ishlash va chiqarish. "
            "Kod yozishdan oldin kamida uchta test holatini yozib oling: oddiy holat, chegaraviy holat va xato yoki kutilmagan input."
        )
    else:
        extra = (
            f"{lesson_case['advanced']} "
            "Yuqori darajada faqat 'ishladi' degan natija yetarli emas: kod o'qilishi, test qilinishi, kengaytirilishi va xato inputlarga chidamli bo'lishi kerak. "
            "Yechim tanlaganda samaradorlik, o'qiluvchanlik va xavfsizlik o'rtasidagi muvozanatni albatta izohlang."
        )

    return f"""# {topic['title']} ({LEVEL_LABELS[level]} daraja)

## Maqsad
Bu darsning maqsadi - {topic['focus']} bo'yicha {descriptor['goal']}. {descriptor['depth']}

## Real dars vaziyati
{lesson_case['case']} Bu vaziyatda mavzu nazariya bo'lib qolmaydi: talaba uni kichik loyiha, tekshiruv yoki kod review jarayonida ishlatadi. Dars davomida "nima uchun aynan shunday yozilyapti?" degan savolga javob berish asosiy maqsad bo'ladi.

## Asosiy tushunchalar
{points}

Ushbu tushunchalar bir-biridan ajralgan holda emas, bitta dastur ichida hamkorlikda ishlaydi. Foydalanuvchi kiritgan qiymat avval o'qiladi, kerak bo'lsa tekshiriladi, keyin hisoblashga uzatiladi va oxirida natija chiqariladi. Dasturchi har bir bosqichda ma'lumot qaysi tipda ekanini, qaysi operator yoki metod ishlatilayotganini va xato yuz bersa dastur qanday javob berishini bilishi kerak.

## C# misol
```csharp
{topic['code']}
```

Bu misol mavzuning eng muhim g'oyasini kichik kod orqali ko'rsatadi. Kodni ko'chirib ishlatishdan oldin uning har bir satrini izohlang: qaysi satr qiymat yaratadi, qaysi satr shart yoki hisoblash bajaradi, qaysi satr natijani chiqaradi. Misoldagi kamida ikkita qiymatni o'zgartiring va natija qanday o'zgarishini yozib boring.

## Qadam-baqadam izoh
1. Masalani oddiy gapga aylantiring: dastur nimani qabul qiladi va nimani qaytaradi?
2. Kerakli tushunchalarni belgilang: {", ".join(topic["key_points"][:3])}.
3. Kodni kichik qismlarga ajrating: input, hisoblash, tekshirish, output.
4. Bitta oddiy test va bitta chekka test bilan natijani solishtiring.

## Amaliy qo'llash
{examples}

{extra}

## Kichik amaliy case
{lesson_case['mini_task']} Topshiriqni bajarishda avval algoritmni 3-5 qadamga yozing, keyin C# kodga o'tkazing. Natijani faqat bitta input bilan emas, kamida uch xil holatda tekshiring.

## Ko'p uchraydigan xatolar
{pitfalls}

Xatoni topish uchun dasturga kichik input bering, kutgan natijangizni oldindan yozib oling va haqiqiy natija bilan solishtiring. Agar farq bo'lsa, muammo sintaksisdami, tip tanlashdami, shart tartibidami yoki algoritmning o'zidami, shuni ajrating. Xatoni tuzatgandan keyin eski inputni qayta sinab ko'ring.

## Mustahkamlash
{descriptor['practice']} Dars oxirida talaba mavzuga oid kamida bitta kichik masalani mustaqil yechishi, yechimda ishlatilgan tushunchalarni sanab berishi va bitta chekka holatni tekshirishi kerak. O'qituvchi baholaganda kod ishlashidan tashqari izohning aniq yozilganiga ham qaraydi.
"""


def option_set(correct, wrong_1, wrong_2, wrong_3, position):
    options = [wrong_1, wrong_2, wrong_3]
    options.insert(position, correct)
    return options, position


def build_questions(topic, level):
    points = topic["key_points"]
    label = LEVEL_LABELS[level]
    focus = topic["focus"]

    templates = [
        (
            f"{label} darajada '{topic['title']}' mavzusining asosiy maqsadi nima?",
            f"{focus}ni tushunish va amalda qo'llash",
            "faqat dizayn ranglarini tanlash",
            "kompyuterni o'chirish tartibini yodlash",
            "internet tezligini o'lchash",
            f"Bu savol mavzuning markaziy yo'nalishini tekshiradi: {focus}.",
        ),
        (
            f"'{points[0]}' tushunchasi bu mavzuda nima uchun muhim?",
            "kodning mazmunini va bajarilish sababini tushuntirishga yordam beradi",
            "fayl nomini avtomatik o'zgartiradi",
            "kompilyatorni butunlay keraksiz qiladi",
            "har doim grafik interfeys yaratadi",
            f"{points[0]} mavzuni to'g'ri tushunish uchun tayanch tushunchalardan biridir.",
        ),
        (
            f"C# kodida '{points[1]}' bilan ishlaganda eng to'g'ri yondashuv qaysi?",
            "aniq nomlash, to'g'ri sintaksis va test holatlari bilan tekshirish",
            "har bir satrni tasodifiy yozib ko'rish",
            "xatolarni ko'rmaslik uchun dasturni ishga tushirmaslik",
            "barcha qiymatlarni bitta matnga aylantirish",
            "C# da kod ishonchli bo'lishi uchun sintaksis, tip va test birga tekshiriladi.",
        ),
        (
            f"Quyidagilardan qaysi biri '{topic['title']}' mavzusida amaliy misol bo'la oladi?",
            topic["examples"][0],
            "monitor yorqinligini sozlash",
            "papka rangini almashtirish",
            "klaviatura tilini tanlash",
            "Amaliy misol mavzudagi tushunchani dastur ichida ishlatishni ko'rsatishi kerak.",
        ),
        (
            f"'{points[2]}' bo'yicha keng tarqalgan xato qaysi?",
            topic["pitfalls"][0],
            "kodga izoh yozish",
            "o'zgaruvchi nomini mazmunli tanlash",
            "test natijasini solishtirish",
            "Xato odatda tushuncha noto'g'ri talqin qilinganda yoki chekka holat hisobga olinmaganda yuz beradi.",
        ),
        (
            f"{label} testida mavzuni o'zlashtirishni qanday tekshirish ma'qul?",
            "kichik dastur yozib, kamida bir nechta input bilan natijani solishtirish",
            "faqat nazariy sarlavhani yodlash",
            "kodni hech qachon ishga tushirmaslik",
            "bitta javobni barcha savollarga qo'llash",
            "Dasturlash mavzusi nazariya va amaliy tekshiruv birga bo'lganda yaxshi o'zlashtiriladi.",
        ),
        (
            f"'{points[3]}' tushunchasi noto'g'ri ishlatilsa nima bo'lishi mumkin?",
            "dastur noto'g'ri natija beradi yoki bajarilish vaqtida xato yuz beradi",
            "dastur doimo tezroq ishlaydi",
            "barcha xatolar avtomatik tuzaladi",
            "foydalanuvchi input kiritolmaydi",
            "Tayanch tushunchalarni noto'g'ri qo'llash sintaksis, mantiq yoki runtime xatosiga olib keladi.",
        ),
        (
            f"'{topic['title']}' mavzusida yaxshi kodning belgisi qaysi?",
            "o'qilishi oson, maqsadi aniq va test holatlari bilan tekshirilgan bo'lishi",
            "iloji boricha uzun va takroriy bo'lishi",
            "nomlar mazmunsiz bo'lishi",
            "faqat bitta holatda ishlashi",
            "Yaxshi kod ishlashi bilan birga tushunarli va tekshiriladigan bo'lishi kerak.",
        ),
        (
            f"'{points[4]}' bo'yicha chekka holatni tekshirish nimaga kerak?",
            "oddiy inputdan tashqari kutilmagan vaziyatlarda ham yechim to'g'riligini bilish uchun",
            "kod hajmini sun'iy oshirish uchun",
            "kompilyatsiyani sekinlashtirish uchun",
            "dastur natijasini yashirish uchun",
            "Chekka holatlar real ishlashda ko'p uchraydigan yashirin xatolarni ochib beradi.",
        ),
        (
            f"{label} daraja yakunida talaba nimani tushuntira olishi kerak?",
            f"{topic['title']} mavzusidagi asosiy tushunchalar, misol kod va xatolardan qochish yo'lini",
            "faqat dars tartib raqamini",
            "faqat IDE oynasining rangini",
            "faqat kompyuter xotirasi hajmini",
            "Daraja yakunida talaba mavzuni izohlashi, kodda qo'llashi va xatoni tahlil qilishi kerak.",
        ),
    ]

    questions = []
    for index, (question, correct, wrong_1, wrong_2, wrong_3, explanation) in enumerate(templates, start=1):
        options, correct_answer = option_set(correct, wrong_1, wrong_2, wrong_3, (index - 1) % 4)
        questions.append(
            {
                "question": f"T{topic['number']:02d}-{LEVEL_CODES[level]}-{index:02d}. {question}",
                "options": options,
                "correct_answer": correct_answer,
                "explanation": explanation,
                "order": index,
            }
        )
    return questions


TASK_STARTER_CODE = """using System;
using System.Linq;
using System.Collections.Generic;

class Program
{
    static void Main()
    {
        // TODO: inputni o'qing, masalani yeching va javobni Console.WriteLine bilan chiqaring.
    }
}
"""


TASK_SKILLS = {
    "beginner": [
        ("Termin registri", "bitta mavzuga oid terminni Trim() qilib, katta harflarda chiqarish"),
        ("So'zlar soni", "mavzuga oid qisqa jumladagi so'zlar sonini aniqlash"),
        ("Oddiy shart", "berilgan ball o'tish chegarasidan o'tgan-o'tmaganini tekshirish"),
        ("Uzun termin", "ikki termin ichidan uzunrog'ini chiqarish"),
        ("Birinchi belgi", "terminning birinchi belgisini katta harfda chiqarish"),
        ("Sonlar yig'indisi", "mavzu bo'yicha uchta ko'rsatkich yig'indisini hisoblash"),
        ("Juft indekslar", "berilgan sonlar orasidan juftlarini sanash"),
        ("Matn uzunligi", "bo'shliqsiz belgilar sonini topish"),
        ("Tartib raqami", "mavzu raqami va kiritilgan nomni formatlab chiqarish"),
        ("YES/NO tekshiruv", "kiritilgan satr bo'sh emasligini tekshirish"),
    ],
    "intermediate": [
        ("Qiymatlar tahlili", "mavzu bo'yicha berilgan sonli ro'yxatdan maksimumni topish"),
        ("Termin filtri", "minimal uzunlikdan katta yoki teng terminlarni sanash"),
        ("Natija o'rtachasi", "test natijalari o'rtachasini butun qismigacha hisoblash"),
        ("Eng kuchli belgi", "term:value yozuvlari orasidan eng katta value egasini topish"),
        ("Takrorlanmas tushunchalar", "takroriy terminlarni olib tashlab sanash"),
        ("Prefix qidiruvi", "berilgan prefiks bilan boshlanadigan terminlar sonini topish"),
        ("Chegara tekshiruvi", "qiymat ruxsat etilgan oraliqda ekanini aniqlash"),
        ("Tushunchalar tartibi", "terminlar ro'yxatini teskari tartibda chiqarish"),
        ("Daraja kodi", "level kodini to'liq nomga almashtirish"),
        ("Xato signali", "ERROR so'zi uchrasa xatolik borligini chiqarish"),
    ],
    "advanced": [
        ("Matn normalizatsiyasi", "matnni trim, lower va bo'shliqlarni bitta '-' belgisi bilan normallashtirish"),
        ("Reyting tahlili", "name:score yozuvlaridan eng yuqori score egasini topish"),
        ("Chekka input himoyasi", "bo'sh yoki whitespace input kelganda EMPTY qaytarish"),
        ("Tushunchalarni guruhlash", "terminlarni birinchi harfi bo'yicha guruhlab sanash"),
        ("Natijalar medianasi", "sonlar ro'yxatining median qiymatini topish"),
        ("Kengaytirilgan validatsiya", "hamma qiymat 0..100 oralig'ida bo'lsa VALID chiqarish"),
        ("Saralangan natija", "vergul bilan ajratilgan terminlarni tartiblab chiqarish"),
        ("Buyruqlar tarixi", "PUSH/POP buyruqlari yakunida stack tepasini chiqarish"),
        ("Sintaksis balansi", "qavslar balanslangan bo'lsa OK chiqarish"),
        ("Belgilar analizatori", "matnda harf, raqam va boshqa belgilar sonini chiqarish"),
    ],
}


def _compact_text(value):
    return " ".join(str(value).replace("'", "").replace("`", "").split())


def _task_cases(topic, level, order):
    points = [_compact_text(point) for point in topic["key_points"]]
    topic_no = topic["number"]
    base = topic_no + order

    cases_by_order = {
        1: [
            {"input": f"  {points[0]}  ", "output": points[0].upper()},
            {"input": f"  {points[1]}  ", "output": points[1].upper()},
        ],
        2: [
            {"input": f"{points[0]} {points[1]} {points[2]}", "output": "3"},
            {"input": f"{points[3]} {points[4]}", "output": "2"},
        ],
        3: [
            {"input": "7", "output": "PASS"},
            {"input": "6", "output": "RETRY"},
        ],
        4: [
            {"input": f"{points[0]}\n{points[1]} {points[2]}", "output": max(points[0], f"{points[1]} {points[2]}", key=len)},
            {"input": f"{points[3]}\n{points[4]}", "output": max(points[3], points[4], key=len)},
        ],
        5: [
            {"input": points[0], "output": points[0][0].upper()},
            {"input": points[3], "output": points[3][0].upper()},
        ],
        6: [
            {"input": f"{topic_no} {order} {base}", "output": str(topic_no + order + base)},
            {"input": f"{base} {base + 1} {base + 2}", "output": str(base * 3 + 3)},
        ],
        7: [
            {"input": f"{topic_no} {order} {base} {base + 1}", "output": str(sum(1 for n in [topic_no, order, base, base + 1] if n % 2 == 0))},
            {"input": "1 3 5 7", "output": "0"},
        ],
        8: [
            {"input": f"{points[0]} {points[1]}", "output": str(len(f"{points[0]}{points[1]}"))},
            {"input": points[2], "output": str(len(points[2].replace(" ", "")))},
        ],
        9: [
            {"input": "Knight", "output": f"T{topic_no:02d}-Knight"},
            {"input": "Recruit", "output": f"T{topic_no:02d}-Recruit"},
        ],
        10: [
            {"input": points[0], "output": "YES"},
            {"input": "   ", "output": "NO"},
        ],
    }

    if level == "intermediate":
        return {
            1: [{"input": f"{topic_no} {base} {order}", "output": str(max(topic_no, base, order))}, {"input": "3 9 4 1", "output": "9"}],
            2: [{"input": f"4\n{points[0]}\n{points[1]}\n{points[2]}\n{points[3]}\n5", "output": str(sum(len(p) >= 5 for p in points[:4]))}, {"input": "3\nab\nabcd\nabcdef\n4", "output": "2"}],
            3: [{"input": "70 80 90", "output": "80"}, {"input": "6 7 8 9", "output": "7"}],
            4: [{"input": f"{points[0]}:{base}\n{points[1]}:{base + 5}", "output": points[1]}, {"input": "a:1\nb:3\nc:2", "output": "b"}],
            5: [{"input": f"{points[0]} {points[1]} {points[0]} {points[2]}", "output": "3"}, {"input": "x x y", "output": "2"}],
            6: [{"input": f"{points[0][0]}\n{points[0]} {points[1]} {points[2]}", "output": str(sum(p.startswith(points[0][0]) for p in points[:3]))}, {"input": "a\narray async await", "output": "3"}],
            7: [{"input": "0 50 100", "output": "YES"}, {"input": "-1 20 101", "output": "NO"}],
            8: [{"input": f"{points[0]} {points[1]} {points[2]}", "output": f"{points[2]} {points[1]} {points[0]}"}, {"input": "one two", "output": "two one"}],
            9: [{"input": "BEG", "output": "beginner"}, {"input": "ADV", "output": "advanced"}],
            10: [{"input": "build OK", "output": "OK"}, {"input": "compile ERROR line 3", "output": "ERROR"}],
        }[order]

    if level == "advanced":
        return {
            1: [{"input": f"  {points[0]} {points[1]}  ", "output": f"{points[0]}-{points[1]}".lower()}, {"input": "  CSharp Runtime  ", "output": "csharp-runtime"}],
            2: [{"input": f"{points[0]}:{base}\n{points[1]}:{base + 8}\n{points[2]}:{base + 3}", "output": f"{points[1]} {base + 8}"}, {"input": "a:4\nb:9\nc:7", "output": "b 9"}],
            3: [{"input": "   ", "output": "EMPTY"}, {"input": points[0], "output": points[0]}],
            4: [{"input": f"{points[0]} {points[1]} {points[2]} {points[3]}", "output": str(len({p[0].lower() for p in points[:4]}))}, {"input": "alpha array beta bool", "output": "2"}],
            5: [{"input": "1 5 9", "output": "5"}, {"input": "2 4 8 10", "output": "6"}],
            6: [{"input": "0 50 100", "output": "VALID"}, {"input": "10 120", "output": "INVALID"}],
            7: [{"input": f"{points[2]},{points[0]},{points[1]}", "output": ",".join(sorted(points[:3]))}, {"input": "z,a,b", "output": "a,b,z"}],
            8: [{"input": "PUSH 1\nPUSH 2\nPOP\nPUSH 3", "output": "3"}, {"input": "PUSH 9\nPOP", "output": "EMPTY"}],
            9: [{"input": "(()())", "output": "OK"}, {"input": "(()", "output": "ERROR"}],
            10: [{"input": "C# 2026!", "output": "1 4 3"}, {"input": "ABC123", "output": "3 3 0"}],
        }[order]

    return cases_by_order[order]


def build_exercise_tasks(topic, level):
    level_label = LEVEL_LABELS[level]
    level_code = LEVEL_CODES[level]
    tasks = []

    for order, (skill_title, skill_goal) in enumerate(TASK_SKILLS[level], start=1):
        concept = topic["key_points"][(order - 1) % len(topic["key_points"])]
        cases = _task_cases(topic, level, order)
        title = f"T{topic['number']:02d}-{level_code}-{order:02d}: {topic['title']} - {skill_title}"
        description = (
            f"{topic['title']} mavzusi uchun {level_label} daraja exercise.\n\n"
            f"Vazifa: {skill_goal}.\n"
            f"Mavzu bilan bog'liqlik: yechimda '{concept}' tushunchasini amaliy kod orqali mustahkamlang. "
            f"Bu mashq {topic['focus']} bo'yicha {level_label.lower()} bosqichdagi ko'nikmani tekshiradi.\n\n"
            "Kirish: masala shartida berilgan formatdagi qiymatlar.\n"
            "Chiqish: talab qilingan yagona javobni Console.WriteLine orqali chiqaring."
        )
        tasks.append(
            {
                "task_type": Task.TaskType.ALGORITHM if order <= 6 else Task.TaskType.DEBUG,
                "title": title,
                "description": description,
                "starter_code": TASK_STARTER_CODE,
                "expected_output": cases[0]["output"],
                "test_cases": cases,
                "time_limit_ms": 2000,
                "memory_limit_mb": 256,
                "max_score": 1,
                "order": order,
                "is_active": True,
            }
        )

    return tasks


def build_project_task(topic, level):
    level_label = LEVEL_LABELS[level]
    level_code = LEVEL_CODES[level]
    key_points = ", ".join(topic["key_points"])
    if level == "beginner":
        scope = "3-5 ta kichik input bilan ishlaydigan konsol dastur"
        expectations = "asosiy tushunchalarni ko'rsatish, toza kiritish-chiqarish va qisqa izoh"
    elif level == "intermediate":
        scope = "kamida 2 ta metod, shart/sikl va test holatlari bor konsol dastur"
        expectations = "yechimni modullarga ajratish, inputni tekshirish va natijani izchil formatlash"
    else:
        scope = "chekka holatlar, validatsiya va refaktor qilingan metodlarga ega mini loyiha"
        expectations = "barqarorlik, o'qiladigan kod, xatolarni boshqarish va kamida 5 ta test holati"

    return {
        "task_type": Task.TaskType.MINI_PROJECT,
        "title": f"T{topic['number']:02d}-{level_code}-P: {topic['title']} mini loyiha",
        "description": (
            f"{topic['title']} mavzusi uchun {level_label} daraja loyiha.\n\n"
            f"Loyiha: {scope} yarating.\n"
            f"Asosiy tushunchalar: {key_points}.\n"
            f"Baholashda quyidagilar ko'riladi: {expectations}.\n\n"
            "Topshirish: C# kodi, qisqa izoh, ishlash namunasi va tekshirgan testlaringizni yuboring. "
            "Bu loyiha o'qituvchi tomonidan 0-10 ball oralig'ida baholanadi."
        ),
        "starter_code": TASK_STARTER_CODE,
        "expected_output": "",
        "test_cases": [],
        "time_limit_ms": 2000,
        "memory_limit_mb": 256,
        "max_score": Task.PROJECT_SCORE_MAX,
        "order": 11,
        "is_active": True,
    }


class Command(BaseCommand):
    help = "Seed 1-semestr uchun 15 mavzu, 45 lecture content va 450 test savol."

    def add_arguments(self, parser):
        parser.add_argument(
            "--keep-existing-questions",
            action="store_true",
            help="Existing questions are kept; only missing questions are appended. Default: replace every test's 10 questions.",
        )

    def handle(self, *args, **options):
        User = get_user_model()
        author = (
            User.objects.filter(username="umarzoda_shohruh", role="teacher").order_by("id").first()
            or User.objects.filter(role="teacher").order_by("id").first()
            or User.objects.filter(is_superuser=True).order_by("id").first()
            or User.objects.filter(role__in=["admin", "superadmin"]).order_by("id").first()
        )

        with transaction.atomic():
            module, _ = Module.objects.update_or_create(
                number=1,
                defaults={
                    "title": "1-semestr: C# dasturlash asoslari",
                    "description": "C# dasturlash tiliga kirish, asosiy sintaksis, turlar, operatorlar, shart, sikl, massiv, satr va metodlar.",
                    "is_active": True,
                },
            )

            created_topics = 0
            upserted_contents = 0
            upserted_tests = 0
            created_questions = 0
            upserted_exercises = 0
            upserted_projects = 0

            for topic_data in TOPICS:
                topic, topic_created = Topic.objects.update_or_create(
                    module=module,
                    number=topic_data["number"],
                    defaults={
                        "title": topic_data["title"],
                        "description": topic_data["focus"],
                        "difficulty": Topic.Difficulty.MEDIUM,
                        "order": topic_data["number"],
                        "is_active": True,
                    },
                )
                created_topics += int(topic_created)

                for level in LEVELS:
                    TopicLevelContent.objects.update_or_create(
                        topic=topic,
                        level=level,
                        defaults={
                            "video_url": "",
                            "lecture_text": lecture_text(topic_data, level),
                            "resources": level_resources(topic_data, level),
                            "created_by": author,
                        },
                    )
                    upserted_contents += 1

                    test, _ = LevelTest.objects.update_or_create(
                        topic=topic,
                        level=level,
                        defaults={
                            "title": f"{topic_data['title']} - {LEVEL_LABELS[level]} testi",
                            "pass_score": 7,
                            "created_by": author,
                            "is_active": True,
                        },
                    )
                    upserted_tests += 1

                    questions = build_questions(topic_data, level)
                    if options["keep_existing_questions"]:
                        existing_count = test.questions.count()
                        questions_to_create = questions[existing_count:]
                    else:
                        test.questions.all().delete()
                        questions_to_create = questions

                    LevelTestQuestion.objects.bulk_create(
                        LevelTestQuestion(test=test, **question) for question in questions_to_create
                    )
                    created_questions += len(questions_to_create)

                    for task_defaults in build_exercise_tasks(topic_data, level):
                        order = task_defaults.pop("order")
                        Task.objects.update_or_create(
                            topic=topic,
                            level=level,
                            task_category=Task.TaskCategory.EXERCISE,
                            order=order,
                            defaults=task_defaults,
                        )
                        upserted_exercises += 1

                    project_defaults = build_project_task(topic_data, level)
                    project_order = project_defaults.pop("order")
                    Task.objects.update_or_create(
                        topic=topic,
                        level=level,
                        task_category=Task.TaskCategory.PROJECT,
                        order=project_order,
                        defaults=project_defaults,
                    )
                    upserted_projects += 1

        module_topics = Topic.objects.filter(module__number=1)
        contents_count = TopicLevelContent.objects.filter(topic__module__number=1).count()
        tests_count = LevelTest.objects.filter(topic__module__number=1).count()
        questions_count = LevelTestQuestion.objects.filter(test__topic__module__number=1).count()
        exercises_count = Task.objects.filter(topic__module__number=1, task_category=Task.TaskCategory.EXERCISE).count()
        projects_count = Task.objects.filter(topic__module__number=1, task_category=Task.TaskCategory.PROJECT).count()

        self.stdout.write(self.style.SUCCESS("1-semestr kontenti bazaga kiritildi."))
        self.stdout.write(f"Yangi topic: {created_topics}")
        self.stdout.write(f"Module 1 topic count: {module_topics.count()}")
        self.stdout.write(f"Lecture content count: {contents_count}")
        self.stdout.write(f"Level test count: {tests_count}")
        self.stdout.write(f"Created question count this run: {created_questions}")
        self.stdout.write(f"Total test question count: {questions_count}")
        self.stdout.write(f"Upserted content/test: {upserted_contents}/{upserted_tests}")
        self.stdout.write(f"Upserted exercise/project tasks: {upserted_exercises}/{upserted_projects}")
        self.stdout.write(f"Total exercise/project tasks: {exercises_count}/{projects_count}")
