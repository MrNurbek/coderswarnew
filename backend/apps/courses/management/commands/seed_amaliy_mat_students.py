import random
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.courses.models import Topic, TopicScore
from apps.users.models import Group, GroupMembership, StudentProfile


FACULTY = "Amaliy matematika"
COURSE_YEAR = 1
USERNAME_PREFIX = "am1"


MALE_FIRST_NAMES = [
    "Azizbek", "Bekzod", "Javohir", "Diyorbek", "Sardor", "Shahzod", "Oybek",
    "Ulugbek", "Jasurbek", "Abdulaziz", "Sherzod", "Sanjar", "Temurbek",
    "Nodirbek", "Firdavs", "Bobur", "Jamshid", "Asadbek", "Muhammadali",
    "Mirjalol", "Islom", "Akbar", "Behruz", "Ibrohim", "Sirojiddin",
]

FEMALE_FIRST_NAMES = [
    "Madina", "Sevinch", "Dilnoza", "Malika", "Mohinur", "Shahnoza", "Zilola",
    "Gulnoza", "Maftuna", "Nilufar", "Durdona", "Aziza", "Rayhona", "Shahzoda",
    "Nargiza", "Lobar", "Farangiz", "Muslima", "Munisa", "Gulbahor",
    "Madinabonu", "Asal", "Zarina", "Charos", "Ruxshona",
]

SURNAMES = [
    "Karimov", "Tursunov", "Rahimov", "Abdullayev", "Xolmatov", "Yusupov",
    "Ergashev", "Rasulov", "Saidov", "Nazarov", "Qodirov", "Murodov",
    "Aliyev", "Hasanov", "Husanov", "Ismoilov", "Jumayev", "Norboyev",
    "Umarov", "Rustamov", "Sharipov", "Mahmudov", "Tohirov", "Sultonov",
    "Hamroyev", "Jo'rayev", "Olimov", "Sobirov", "Yo'ldoshev", "Raxmonov",
]


@dataclass(frozen=True)
class UniversityPlan:
    slug: str
    title: str
    total: int
    grade_distribution: dict
    groups: tuple


UNIVERSITIES = [
    UniversityPlan(
        slug="terdu",
        title="TerDU",
        total=52,
        grade_distribution={5: 15, 4: 22, 3: 11, 2: 4},
        groups=("TerDU AM-101", "TerDU AM-102"),
    ),
    UniversityPlan(
        slug="fardu",
        title="Farg'ona DU",
        total=70,
        grade_distribution={5: 19, 4: 33, 3: 12, 2: 6},
        groups=("FarDU AM-101", "FarDU AM-102"),
    ),
    UniversityPlan(
        slug="guldu",
        title="GulDU",
        total=95,
        grade_distribution={5: 28, 4: 44, 3: 14, 2: 9},
        groups=("GulDU AM-101", "GulDU AM-102", "GulDU AM-103"),
    ),
]


SCORE_BY_GRADE = {
    5: {"mo_score": 15, "ko_score": 35, "fa_score": 20, "fa_project_score": 10, "re_score": 10, "re_peer_score": 10},
    4: {"mo_score": 13, "ko_score": 30, "fa_score": 18, "fa_project_score": 8, "re_score": 8, "re_peer_score": 8},
    3: {"mo_score": 11, "ko_score": 25, "fa_score": 14, "fa_project_score": 7, "re_score": 6, "re_peer_score": 7},
    2: {"mo_score": 8, "ko_score": 20, "fa_score": 11, "fa_project_score": 5, "re_score": 5, "re_peer_score": 6},
}


class Command(BaseCommand):
    help = "Seed 217 random Uzbek 1st-year Amaliy matematika students with semester-1 scores."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="",
            help="Optional shared password for generated students. Empty value creates unusable passwords.",
        )
        parser.add_argument(
            "--reset-scores",
            action="store_true",
            help="Delete generated students' existing semester-1 TopicScore rows before recreating them.",
        )

    def handle(self, *args, **options):
        random.seed(20260603)
        User = get_user_model()
        semester_topics = list(Topic.objects.filter(module__number=1).order_by("number"))
        if len(semester_topics) != 15:
            raise SystemExit("1-semestr uchun 15 ta topic topilmadi. Avval seed_semester1_content ni ishga tushiring.")

        created_users = 0
        updated_users = 0
        created_groups = 0
        memberships = 0
        score_rows = 0

        with transaction.atomic():
            for plan in UNIVERSITIES:
                groups, new_groups = self._ensure_groups(plan)
                created_groups += new_groups
                plan_group_ids = [group.id for group in groups]

                grade_sequence = self._grade_sequence(plan.grade_distribution)
                for index, grade in enumerate(grade_sequence, start=1):
                    group = groups[(index - 1) % len(groups)]
                    user, created = self._upsert_student(User, plan, index, group, grade, options["password"])
                    created_users += int(created)
                    updated_users += int(not created)

                    GroupMembership.objects.filter(student=user, group_id__in=plan_group_ids).exclude(group=group).delete()
                    _, membership_created = GroupMembership.objects.get_or_create(student=user, group=group)
                    memberships += int(membership_created)

                    if options["reset_scores"]:
                        TopicScore.objects.filter(student=user, topic__in=semester_topics).delete()

                    score_rows += self._seed_scores(user, semester_topics, grade)

                    profile, _ = StudentProfile.objects.get_or_create(user=user)
                    profile.character = profile.character or self._character_for(index)
                    profile.diagnostic_completed = True
                    profile.current_streak = max(profile.current_streak, random.randint(8, 21))
                    profile.max_streak = max(profile.max_streak, profile.current_streak + random.randint(3, 12))
                    profile.last_active = timezone.localdate()
                    profile.save(update_fields=[
                        "character", "diagnostic_completed", "current_streak",
                        "max_streak", "last_active", "updated_at",
                    ])
                    profile.recalculate()

        self.stdout.write(self.style.SUCCESS("Amaliy matematika 1-kurs talabalari bazaga kiritildi."))
        self.stdout.write(f"Universitetlar: {len(UNIVERSITIES)}")
        self.stdout.write(f"Guruhlar: {sum(len(p.groups) for p in UNIVERSITIES)} (yangi: {created_groups})")
        self.stdout.write(f"Talabalar: {sum(p.total for p in UNIVERSITIES)} (yangi: {created_users}, yangilangan: {updated_users})")
        self.stdout.write(f"Yangi membership: {memberships}")
        self.stdout.write(f"Upsert qilingan TopicScore: {score_rows}")

    def _ensure_groups(self, plan):
        groups = []
        created_count = 0
        for order, name in enumerate(plan.groups, start=1):
            code = f"{plan.slug.upper()}-AM-10{order}"
            group, created = Group.objects.update_or_create(
                code=code,
                defaults={
                    "name": f"{name} - {plan.title}",
                    "year": COURSE_YEAR,
                    "faculty": FACULTY,
                },
            )
            groups.append(group)
            created_count += int(created)
        return groups, created_count

    def _grade_sequence(self, distribution):
        grades = []
        for grade, count in distribution.items():
            grades.extend([grade] * count)
        random.shuffle(grades)
        return grades

    def _upsert_student(self, User, plan, index, group, grade, password):
        first_name, last_name = self._person_name(index)
        username = f"{USERNAME_PREFIX}_{plan.slug}_{index:03d}"
        email = f"{username}@students.coderswar.local"
        user, created = User.objects.update_or_create(
            username=username,
            defaults={
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "role": User.Role.STUDENT,
                "is_active": True,
                "is_verified": True,
                "bio": f"{plan.title}; {FACULTY}; 1-kurs; {group.code}; umumiy baho: {grade}",
            },
        )
        if created or password:
            if password:
                user.set_password(password)
            else:
                user.set_unusable_password()
            user.save(update_fields=["password"])
        return user, created

    def _person_name(self, index):
        is_male = index % 2 == 1
        first_pool = MALE_FIRST_NAMES if is_male else FEMALE_FIRST_NAMES
        first_name = random.choice(first_pool)
        surname = random.choice(SURNAMES)
        if not is_male and surname.endswith("ov"):
            surname = f"{surname}a"
        elif not is_male and surname.endswith("ev"):
            surname = f"{surname}a"
        return first_name, surname

    def _seed_scores(self, user, topics, grade):
        score_values = SCORE_BY_GRADE[grade]
        count = 0
        now = timezone.now()
        for topic in topics:
            TopicScore.objects.update_or_create(
                student=user,
                topic=topic,
                defaults={
                    **score_values,
                    "beginner_test_passed": True,
                    "intermediate_test_passed": True,
                    "advanced_test_passed": True,
                    "attempt_count": random.randint(1, 4),
                    "is_completed": True,
                    "completed_at": now,
                },
            )
            count += 1
        return count

    def _character_for(self, index):
        choices = [
            StudentProfile.Character.WARRIOR,
            StudentProfile.Character.RANGER,
            StudentProfile.Character.SORCERESS,
            StudentProfile.Character.KNIGHT,
            StudentProfile.Character.LADY_KNIGHT,
        ]
        return choices[index % len(choices)]
