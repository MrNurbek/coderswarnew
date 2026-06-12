from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from datetime import timedelta

from apps.courses.models import Module, Task, Topic
from apps.users.models import StudentProfile, User

from .models import Clan, ClanMembership
from .routing import websocket_urlpatterns


class DuelRoomIdTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='duel_student',
            password='Testpass123!',
            role=User.Role.STUDENT,
            is_verified=True,
        )
        StudentProfile.objects.create(user=self.user)

        module = Module.objects.create(number=1, title='Module 1')
        topic = Topic.objects.create(module=module, number=1, title='Topic 1')
        Task.objects.create(
            topic=topic,
            level='beginner',
            task_category='exercise',
            title='Duel task',
            description='Solve it.',
            is_active=True,
        )

        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_created_duel_room_id_has_no_hyphen(self):
        response = self.client.post(
            '/api/game/duels/',
            {'duel_type': 'algorithmic'},
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertNotIn('-', response.data['room_id'])
        self.assertRegex(response.data['room_id'], r'^[A-Z0-9]{12}$')

    def test_websocket_route_accepts_legacy_hyphenated_room_id(self):
        route = websocket_urlpatterns[0]

        self.assertIsNotNone(route.pattern.regex.match('ws/duel/ABC123DEF456/'))
        self.assertIsNotNone(route.pattern.regex.match('ws/duel/ABC123-DE456/'))


class ClanFlowTests(TestCase):
    def setUp(self):
        self.leader = self._student('clan_leader')
        self.member = self._student('clan_member')
        self.other_leader = self._student('other_leader')
        self.client = APIClient()

    def _student(self, username):
        user = User.objects.create_user(
            username=username,
            password='Testpass123!',
            role=User.Role.STUDENT,
            is_verified=True,
        )
        StudentProfile.objects.create(user=user)
        return user

    def _auth(self, user):
        self.client.force_authenticate(user)

    def _create_clan(self, user, name, tag):
        self._auth(user)
        res = self.client.post('/api/game/clans/', {
            'name': name,
            'tag': tag,
            'emblem': 'CW',
            'description': f'{name} clan',
        }, format='json')
        self.assertEqual(res.status_code, 201, res.data)
        return Clan.objects.get(id=res.data['id'])

    def test_create_apply_approve_leave_and_kick_member(self):
        clan = self._create_clan(self.leader, 'Alpha', 'ALP')

        self._auth(self.member)
        apply_res = self.client.post(f'/api/game/clans/{clan.id}/apply/', {'message': 'join'}, format='json')
        self.assertEqual(apply_res.status_code, 200, apply_res.data)

        self._auth(self.leader)
        apps_res = self.client.get(f'/api/game/clans/{clan.id}/applications/')
        self.assertEqual(apps_res.status_code, 200)
        self.assertEqual(len(apps_res.data), 1)

        approve_res = self.client.post(f'/api/game/clans/{clan.id}/applications/{apps_res.data[0]["id"]}/approve/')
        self.assertEqual(approve_res.status_code, 200, approve_res.data)
        self.assertTrue(ClanMembership.objects.filter(clan=clan, user=self.member).exists())

        self._auth(self.member)
        leave_res = self.client.post(f'/api/game/clans/{clan.id}/leave/')
        self.assertEqual(leave_res.status_code, 204)
        self.assertFalse(ClanMembership.objects.filter(clan=clan, user=self.member).exists())

        ClanMembership.objects.create(clan=clan, user=self.member)
        self._auth(self.leader)
        kick_res = self.client.post(f'/api/game/clans/{clan.id}/members/{self.member.id}/kick/')
        self.assertEqual(kick_res.status_code, 200, kick_res.data)
        self.assertFalse(ClanMembership.objects.filter(clan=clan, user=self.member).exists())

    def test_clan_war_create_accept_finish_and_report(self):
        clan1 = self._create_clan(self.leader, 'Alpha', 'ALP')
        clan2 = self._create_clan(self.other_leader, 'Beta', 'BET')

        self._auth(self.leader)
        create_res = self.client.post('/api/game/clan-wars/', {
            'clan2': clan2.id,
            'war_type': 'algorithmic',
            'scheduled_at': (timezone.now() + timedelta(days=1)).isoformat(),
        }, format='json')
        self.assertEqual(create_res.status_code, 201, create_res.data)
        war_id = create_res.data['id']

        self._auth(self.other_leader)
        accept_res = self.client.post(f'/api/game/clan-wars/{war_id}/accept/')
        self.assertEqual(accept_res.status_code, 200, accept_res.data)
        self.assertEqual(accept_res.data['status'], 'in_progress')

        self._auth(self.leader)
        finish_res = self.client.post(f'/api/game/clan-wars/{war_id}/finish/', {
            'winner_clan_id': clan1.id,
            'clan1_score': 3,
            'clan2_score': 1,
        }, format='json')
        self.assertEqual(finish_res.status_code, 200, finish_res.data)
        self.assertEqual(finish_res.data['status'], 'completed')
        self.assertEqual(finish_res.data['winner']['id'], clan1.id)

        clan1.refresh_from_db()
        self.assertEqual(clan1.rating_score, 50)

        report_res = self.client.get(f'/api/game/clans/{clan1.id}/report/')
        self.assertEqual(report_res.status_code, 200, report_res.data)
        self.assertEqual(report_res.data['wars']['wins'], 1)
        self.assertEqual(report_res.data['wars']['completed'], 1)
