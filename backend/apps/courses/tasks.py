"""
Code evaluation helpers.

Production should use Judge0. In local DEBUG development, the optional
LOCAL_CODE_RUNNER setting can run C# with the installed dotnet SDK.
"""
import threading
import time

from celery import shared_task
from kombu.exceptions import OperationalError


def submit_to_judge0_async(submission_id: int):
    """Queue a submission for evaluation."""
    from django.conf import settings

    if settings.DEBUG and not getattr(settings, 'USE_REDIS', False) and not settings.CELERY_TASK_ALWAYS_EAGER:
        _run_in_thread(submission_id)
        return

    try:
        evaluate_submission.delay(submission_id)
    except OperationalError:
        if not settings.DEBUG:
            raise
        _run_in_thread(submission_id)


def _run_in_thread(submission_id: int):
    t = threading.Thread(
        target=_evaluate_submission,
        args=(submission_id,),
        daemon=True,
        name=f'judge0-{submission_id}',
    )
    t.start()


@shared_task(bind=True, name='courses.evaluate_submission', ignore_result=True)
def evaluate_submission(self, submission_id: int):
    """Evaluate submitted code in a Celery worker."""
    _evaluate_submission(submission_id)


def _evaluate_submission(submission_id: int):
    """Evaluate submitted code and persist the result."""
    from django.conf import settings
    from .models import Submission
    from .services import run_csharp_locally

    try:
        sub = Submission.objects.select_related('task').get(id=submission_id)
    except Submission.DoesNotExist:
        return

    sub.status = Submission.Status.RUNNING
    sub.save(update_fields=['status'])

    task = sub.task

    if task.task_category == 'project':
        sub.status = Submission.Status.PASSED
        sub.score_awarded = 0
        sub.save(update_fields=['status', 'score_awarded'])
        return

    if not task.test_cases:
        sub.status = Submission.Status.ERROR
        sub.error_message = 'Bu exercise uchun test case kiritilmagan.'
        sub.save(update_fields=['status', 'error_message'])
        return

    try:
        if getattr(settings, 'LOCAL_CODE_RUNNER', False):
            results = run_csharp_locally(sub.code, task.test_cases, task.time_limit_ms)
        else:
            results = _run_with_judge0(sub.code, task.test_cases)
    except Exception as exc:
        sub.status = Submission.Status.ERROR
        sub.error_message = str(exc)
        sub.save(update_fields=['status', 'error_message'])
        return

    passed = sum(1 for r in results if r.get('passed'))
    all_passed = passed == len(task.test_cases)

    sub.test_results = results
    sub.status = Submission.Status.PASSED if all_passed else Submission.Status.FAILED
    sub.score_awarded = task.max_score if all_passed else 0

    runtimes = [r['runtime_ms'] for r in results if r.get('runtime_ms')]
    memories = [r['memory_kb'] for r in results if r.get('memory_kb')]
    sub.runtime_ms = max(runtimes) if runtimes else None
    sub.memory_kb = max(memories) if memories else None

    sub.save(update_fields=[
        'status', 'test_results', 'score_awarded',
        'runtime_ms', 'memory_kb',
    ])

    if all_passed:
        _post_process_passed_submission(sub, submission_id)


def _run_with_judge0(code: str, test_cases: list) -> list:
    from django.conf import settings
    from .services import judge0_get_result, judge0_submit

    results = []
    for tc in test_cases:
        j0 = judge0_submit(code, tc.get('input', ''), tc.get('output', ''))
        token = j0.get('token')

        result = {}
        for _ in range(settings.JUDGE0_POLL_ATTEMPTS):
            time.sleep(settings.JUDGE0_POLL_INTERVAL)
            result = judge0_get_result(token)
            if result.get('status', {}).get('id', 1) > 2:
                break

        status_id = result.get('status', {}).get('id', 6)
        accepted = status_id == 3
        results.append({
            'input': tc.get('input', ''),
            'expected': tc.get('output', ''),
            'actual': result.get('stdout', '').strip(),
            'status_id': status_id,
            'status_desc': result.get('status', {}).get('description', ''),
            'passed': accepted,
            'runtime_ms': result.get('time') and int(float(result['time']) * 1000),
            'memory_kb': result.get('memory'),
        })
    return results


def _post_process_passed_submission(submission, submission_id: int):
    first_pass = _is_first_passed_task_submission(submission)

    if first_pass:
        _update_fa_score(submission)
        _drop_equipment(submission)

        try:
            from apps.gamification.services import check_and_award_badges
            check_and_award_badges(submission.student)
        except Exception:
            pass
    elif submission.score_awarded:
        submission.score_awarded = 0
        submission.save(update_fields=['score_awarded'])

    try:
        from apps.gamification.consumers import notify_duel_result
        notify_duel_result(submission_id)
    except Exception:
        pass


def _is_first_passed_task_submission(submission) -> bool:
    """Return True only for the first accepted solution of a task by a student."""
    if submission.task.task_category != 'exercise':
        return True

    return not submission.__class__.objects.filter(
        student_id=submission.student_id,
        task_id=submission.task_id,
        status=submission.Status.PASSED,
    ).exclude(id=submission.id).exists()


def _update_fa_score(submission):
    """Update TopicScore after a passed exercise submission."""
    from .models import TopicScore
    try:
        ts, _ = TopicScore.objects.get_or_create(
            student=submission.student,
            topic=submission.task.topic,
        )
        ts.attempt_count += 1
        ts.save(update_fields=['attempt_count'])

        ts.award_task_score(
            level=submission.task.level,
            category=submission.task.task_category,
        )

        if submission.task.task_category == 'exercise' and ts.fa_score > 0:
            _notify_exercise_passed(submission, ts)
    except Exception:
        pass


def _notify_exercise_passed(submission, ts):
    """Notify the student after a passed exercise."""
    try:
        from apps.social.models import Notification
        level_names = {
            'beginner': "Boshlang'ich",
            'intermediate': "O'rta",
            'advanced': 'Yuqori',
        }
        lvl = level_names.get(submission.task.level, submission.task.level)
        fa_total = ts.fa_score + ts.fa_project_score
        Notification.objects.create(
            user=submission.student,
            title='Topshiriq bajarildi!',
            message=(
                f'"{submission.task.title}" ({lvl} daraja) topshirig\'i muvaffaqiyatli bajarildi. '
                f'FA: {fa_total}/30'
            ),
            notif_type='topic',
        )
    except Exception:
        pass


def _drop_equipment(submission):
    """Drop equipment after a passed task and notify the student."""
    try:
        from apps.gamification.models import roll_equipment_drop
        from apps.social.models import Notification

        task = submission.task
        ue = roll_equipment_drop(
            user=submission.student,
            task_level=task.level,
            task_category=task.task_category,
        )
        if not ue:
            return None

        eq = ue.equipment
        rarity_labels = {
            'common': 'Oddiy',
            'rare': 'Noyob',
            'epic': 'Epic',
            'legendary': 'Afsonaviy',
        }
        bonus = []
        if eq.attack_bonus:
            bonus.append(f'+{eq.attack_bonus}% hujum')
        if eq.defense_bonus:
            bonus.append(f'+{eq.defense_bonus}% himoya')

        Notification.objects.create(
            user=submission.student,
            title=f'{eq.icon} Yangi qurol-aslaha topildi!',
            message=(
                f'"{task.title}" topshirig\'ini bajarib '
                f'{rarity_labels.get(eq.rarity, eq.rarity)} darajali '
                f'{eq.icon} {eq.name} qo\'lga kiritdingiz! '
                f'{" ".join(bonus)} Profil -> Inventarda ko\'ring.'
            ),
            notif_type='badge',
            link='/profile.html',
        )
        return ue
    except Exception:
        return None
