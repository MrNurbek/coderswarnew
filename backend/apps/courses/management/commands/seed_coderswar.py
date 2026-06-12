import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.courses.models import (
    LevelTest,
    LevelTestQuestion,
    Module,
    Task,
    Topic,
    TopicLevelContent,
)


LEVEL_LABELS = {
    'beginner': 'Boshlangich',
    'intermediate': 'Orta',
    'advanced': 'Yuqori',
}


EXERCISE_TEMPLATES = [
    {
        'title': 'Ikki va undan ortiq sonlar yigindisi',
        'description': 'Standart inputdan sonlarni oqing va ularning yigindisini chiqaring.',
        'cases': [
            {'input': '2 3', 'output': '5'},
            {'input': '1 2 3 4', 'output': '10'},
        ],
    },
    {
        'title': 'Eng katta sonni topish',
        'description': 'Berilgan sonlar orasidan eng kattasini toping.',
        'cases': [
            {'input': '4 9 2 7', 'output': '9'},
            {'input': '-5 -2 -9', 'output': '-2'},
        ],
    },
    {
        'title': 'Juft sonlar soni',
        'description': 'Inputdagi butun sonlardan nechtasi juft ekanini hisoblang.',
        'cases': [
            {'input': '1 2 3 4 5 6', 'output': '3'},
            {'input': '7 9 11', 'output': '0'},
        ],
    },
    {
        'title': 'Matnni teskari chiqarish',
        'description': 'Bitta qator matn beriladi. Uni teskari tartibda chiqaring.',
        'cases': [
            {'input': 'salom', 'output': 'molas'},
            {'input': 'CodersWar', 'output': 'raWsredoC'},
        ],
    },
    {
        'title': 'Faktorial',
        'description': 'n soni beriladi. n! qiymatini hisoblab chiqaring.',
        'cases': [
            {'input': '5', 'output': '120'},
            {'input': '0', 'output': '1'},
        ],
    },
    {
        'title': 'Palindrom tekshirish',
        'description': 'Matn palindrom bolsa YES, aks holda NO chiqaring.',
        'cases': [
            {'input': 'level', 'output': 'YES'},
            {'input': 'csharp', 'output': 'NO'},
        ],
    },
    {
        'title': 'Sozlar soni',
        'description': 'Berilgan matndagi sozlar sonini hisoblang.',
        'cases': [
            {'input': 'CSharp juda qiziq', 'output': '3'},
            {'input': 'one two three four', 'output': '4'},
        ],
    },
    {
        'title': 'Minimum va maksimum',
        'description': 'Sonlar ichidan minimum va maksimumni topib, bitta qatorda chiqaring.',
        'cases': [
            {'input': '4 1 9 3', 'output': '1 9'},
            {'input': '-2 8 0', 'output': '-2 8'},
        ],
    },
    {
        'title': 'Fibonacci',
        'description': 'n beriladi. 0-indexed Fibonacci sonini chiqaring: F(0)=0, F(1)=1.',
        'cases': [
            {'input': '7', 'output': '13'},
            {'input': '1', 'output': '1'},
        ],
    },
    {
        'title': 'Raqamlar yigindisi',
        'description': 'Butun son beriladi. Uning raqamlari yigindisini chiqaring.',
        'cases': [
            {'input': '12345', 'output': '15'},
            {'input': '9001', 'output': '10'},
        ],
    },
]


STARTER_CODE = """using System;
using System.Linq;

class Program
{
    static void Main()
    {
        // TODO: inputni oqing va javobni Console.WriteLine bilan chiqaring.
    }
}
"""


class Command(BaseCommand):
    help = 'Seed Coders War core data without relying on raw fixture timestamps.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-game',
            action='store_true',
            help='Do not seed badges and equipment.',
        )
        parser.add_argument(
            '--skip-tasks',
            action='store_true',
            help='Do not create generated Side Quest/Duel tasks.',
        )
        parser.add_argument(
            '--force-tasks',
            action='store_true',
            help='Update generated tasks when they already exist.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        counts = {
            'modules': 0,
            'topics': 0,
            'contents': 0,
            'tests': 0,
            'questions': 0,
            'badges': 0,
            'equipment': 0,
            'tasks_created': 0,
            'tasks_updated': 0,
            'tasks_existing': 0,
        }

        self._seed_courses(counts)

        if not options['skip_game']:
            self._seed_game(counts)

        if not options['skip_tasks']:
            self._seed_tasks(counts, force=options['force_tasks'])

        self.stdout.write(self.style.SUCCESS('Coders War seed completed.'))
        for key, value in counts.items():
            self.stdout.write(f'{key}: {value}')

    def _fixture(self, relative_path):
        path = Path(settings.BASE_DIR) / relative_path
        return json.loads(path.read_text(encoding='utf-8'))

    def _seed_courses(self, counts):
        for item in self._fixture('apps/courses/fixtures/initial_data.json'):
            model = item['model']
            pk = item['pk']
            fields = dict(item['fields'])

            if model == 'courses.module':
                Module.objects.update_or_create(pk=pk, defaults=fields)
                counts['modules'] += 1
            elif model == 'courses.topic':
                fields['module_id'] = fields.pop('module')
                Topic.objects.update_or_create(pk=pk, defaults=fields)
                counts['topics'] += 1

        for item in self._fixture('apps/courses/fixtures/plans_and_tests.json'):
            model = item['model']
            pk = item['pk']
            fields = dict(item['fields'])

            if model == 'courses.topiclevelcontent':
                fields['topic_id'] = fields.pop('topic')
                fields['created_by_id'] = fields.pop('created_by', None)
                TopicLevelContent.objects.update_or_create(pk=pk, defaults=fields)
                counts['contents'] += 1
            elif model == 'courses.leveltest':
                fields['topic_id'] = fields.pop('topic')
                fields['created_by_id'] = fields.pop('created_by', None)
                LevelTest.objects.update_or_create(pk=pk, defaults=fields)
                counts['tests'] += 1
            elif model == 'courses.leveltestquestion':
                fields['test_id'] = fields.pop('test')
                LevelTestQuestion.objects.update_or_create(pk=pk, defaults=fields)
                counts['questions'] += 1

    def _seed_game(self, counts):
        from apps.gamification.models import Badge, Equipment

        for item in self._fixture('apps/gamification/fixtures/badges.json'):
            Badge.objects.update_or_create(pk=item['pk'], defaults=item['fields'])
            counts['badges'] += 1

        for item in self._fixture('apps/gamification/fixtures/equipment.json'):
            Equipment.objects.update_or_create(pk=item['pk'], defaults=item['fields'])
            counts['equipment'] += 1

    def _seed_tasks(self, counts, force=False):
        for topic in Topic.objects.filter(is_active=True).order_by('number'):
            for level, level_label in LEVEL_LABELS.items():
                for order, template in enumerate(EXERCISE_TEMPLATES, start=1):
                    defaults = {
                        'task_type': Task.TaskType.ALGORITHM,
                        'title': f'{topic.number}.{order} {template["title"]}',
                        'description': (
                            f'{topic.title} mavzusi uchun {level_label} daraja mashqi.\n\n'
                            f'{template["description"]}'
                        ),
                        'starter_code': STARTER_CODE,
                        'expected_output': template['cases'][0]['output'],
                        'test_cases': template['cases'],
                        'time_limit_ms': 2000,
                        'memory_limit_mb': 256,
                        'max_score': 1,
                        'is_active': True,
                    }
                    self._upsert_task(
                        counts=counts,
                        topic=topic,
                        level=level,
                        category=Task.TaskCategory.EXERCISE,
                        order=order,
                        defaults=defaults,
                        force=force,
                    )

                project_defaults = {
                    'task_type': Task.TaskType.MINI_PROJECT,
                    'title': f'{topic.number}.L {level_label} mini loyiha',
                    'description': (
                        f'{topic.title} mavzusi boyicha kichik konsol loyiha yarating. '
                        'Kod, qisqa izoh va ishlash namunalarini yuboring. '
                        'Bu topshiriqni oqituvchi 0-10 ball oraligida baholaydi.'
                    ),
                    'starter_code': STARTER_CODE,
                    'expected_output': '',
                    'test_cases': [],
                    'time_limit_ms': 2000,
                    'memory_limit_mb': 256,
                    'max_score': Task.PROJECT_SCORE_MAX,
                    'is_active': True,
                }
                self._upsert_task(
                    counts=counts,
                    topic=topic,
                    level=level,
                    category=Task.TaskCategory.PROJECT,
                    order=11,
                    defaults=project_defaults,
                    force=force,
                )

    def _upsert_task(self, counts, topic, level, category, order, defaults, force):
        task = Task.objects.filter(
            topic=topic,
            level=level,
            task_category=category,
            order=order,
        ).first()

        if task:
            if force:
                for field, value in defaults.items():
                    setattr(task, field, value)
                task.save(update_fields=list(defaults.keys()))
                counts['tasks_updated'] += 1
            else:
                counts['tasks_existing'] += 1
            return

        Task.objects.create(
            topic=topic,
            level=level,
            task_category=category,
            order=order,
            **defaults,
        )
        counts['tasks_created'] += 1
