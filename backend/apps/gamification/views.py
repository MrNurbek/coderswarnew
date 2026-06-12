import uuid
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter

from .models import Duel, Clan, ClanMembership, ClanApplication, ClanWar, ClanChat, Badge, UserBadge, Equipment, UserEquipment
from .serializers import (
    DuelSerializer, DuelCreateSerializer,
    ClanSerializer, ClanDetailSerializer, ClanMembershipSerializer,
    ClanWarSerializer, ClanWarCreateSerializer,
    ClanChatSerializer, ClanChatCreateSerializer,
    BadgeSerializer, UserBadgeSerializer,
    EquipmentSerializer, UserEquipmentSerializer,
)


# ─── Permissions ─────────────────────────────────────────────────────────────

class IsStudentOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'


# ─── Online students count ────────────────────────────────────────────────────

class OnlineStudentsCountView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from django.core.cache import cache
        online_ids = cache.get('duel_online_students', set())
        return Response({'online_students_count': len(online_ids)})


# ─── Duel ────────────────────────────────────────────────────────────────────

class DuelViewSet(viewsets.ModelViewSet):
    serializer_class   = DuelSerializer
    permission_classes = [permissions.IsAuthenticated, IsStudentOnly]
    filter_backends    = [DjangoFilterBackend, OrderingFilter]
    filterset_fields   = ['status', 'duel_type']
    ordering_fields    = ['created_at']
    ordering           = ['-created_at']

    def get_queryset(self):
        from django.db.models import Q
        user = self.request.user
        return Duel.objects.filter(
            Q(challenger=user) | Q(opponent=user)
        ).select_related('challenger', 'opponent', 'winner', 'task')

    def get_serializer_class(self):
        if self.action == 'create':
            return DuelCreateSerializer
        return DuelSerializer

    def update(self, request, *args, **kwargs):
        return Response({'detail': 'Duelni bevosita tahrirlash mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def partial_update(self, request, *args, **kwargs):
        return Response({'detail': 'Duelni bevosita tahrirlash mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        return Response({'detail': 'Duelni o\'chirish mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def create(self, request, *args, **kwargs):
        from apps.courses.models import Task
        import random as _rnd

        s = DuelCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        duel_type = s.validated_data.get('duel_type', 'algorithmic')
        task_id   = s.validated_data.get('task')

        # 1) Mavjud kutish holati duelga qo'shilish (matchmaking)
        waiting_qs = Duel.objects.filter(
            status=Duel.Status.WAITING,
            duel_type=duel_type,
            task__isnull=False,
            task__is_active=True,
        ).exclude(challenger=request.user)
        if task_id:
            waiting_qs = waiting_qs.filter(task_id=task_id)
        waiting = waiting_qs.first()

        if waiting:
            waiting.opponent   = request.user
            waiting.status     = Duel.Status.IN_PROGRESS
            from django.utils import timezone
            waiting.started_at = timezone.now()
            waiting.save(update_fields=['opponent', 'status', 'started_at'])
            return Response(DuelSerializer(waiting).data, status=status.HTTP_200_OK)

        # 2) Yangi duel yaratish
        task = None
        if task_id:
            task = Task.objects.filter(id=task_id, is_active=True).first()
        if not task:
            # Random task — boshlang'ich daraja exercise
            tasks = list(Task.objects.filter(
                is_active=True, level='beginner', task_category='exercise'
            ).values_list('id', flat=True))
            if tasks:
                task = Task.objects.get(id=_rnd.choice(tasks))
        if not task:
            return Response({
                'detail': 'Duel uchun faol beginner exercise task topilmadi. Avval seed_coderswar yoki teacher panel orqali task kiriting.'
            }, status=status.HTTP_400_BAD_REQUEST)

        room_id = uuid.uuid4().hex[:12].upper()
        duel = Duel.objects.create(
            challenger=request.user,
            task=task,
            duel_type=duel_type,
            room_id=room_id,
            rating_reward=15,
        )
        return Response(DuelSerializer(duel).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        """Raqibni qo'shish."""
        duel = self.get_object()
        if duel.status != Duel.Status.WAITING:
            return Response({'detail': 'Duel kutilmayapti.'}, status=400)
        if duel.challenger == request.user:
            return Response({'detail': 'O\'z duelingizga kira olmaysiz.'}, status=400)

        duel.opponent = request.user
        duel.status   = Duel.Status.IN_PROGRESS
        from django.utils import timezone
        duel.started_at = timezone.now()
        duel.save(update_fields=['opponent', 'status', 'started_at'])
        return Response(DuelSerializer(duel).data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        duel = self.get_object()
        if duel.challenger != request.user:
            return Response({'detail': 'Faqat boshlagan shaxs bekor qila oladi.'}, status=403)
        if duel.status != Duel.Status.WAITING:
            return Response({'detail': 'Bekor qilib bo\'lmaydi.'}, status=400)
        duel.status = Duel.Status.CANCELLED
        duel.save(update_fields=['status'])
        return Response({'detail': 'Duel bekor qilindi.'})


# ─── Clan ────────────────────────────────────────────────────────────────────

class ClanViewSet(viewsets.ModelViewSet):
    serializer_class   = ClanSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends    = [DjangoFilterBackend, OrderingFilter]
    filterset_fields   = ['is_active']
    ordering_fields    = ['-rating_score']

    def get_queryset(self):
        return Clan.objects.filter(is_active=True).select_related('leader')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ClanDetailSerializer
        return ClanSerializer

    def get_permissions(self):
        student_actions = {
            'create', 'join', 'leave', 'chat', 'send_message',
            'apply', 'applications', 'approve_application',
            'reject_application', 'my_application', 'kick_member',
            'report',
        }
        if self.action in student_actions:
            return [permissions.IsAuthenticated(), IsStudentOnly()]
        return [permissions.IsAuthenticated()]

    def update(self, request, *args, **kwargs):
        return Response({'detail': 'Klanni bevosita tahrirlash mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def partial_update(self, request, *args, **kwargs):
        return Response({'detail': 'Klanni bevosita tahrirlash mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        return Response({'detail': 'Klanni o\'chirish mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def create(self, request, *args, **kwargs):
        """Yangi klan yaratish — yaratuvchi avtomatik Leader bo'ladi."""
        # Foydalanuvchi allaqachon klanga a'zo bo'lmasligi kerak
        if ClanMembership.objects.filter(user=request.user).exists():
            return Response({'detail': 'Siz allaqachon klanga a\'zosiz.'}, status=400)

        s = ClanSerializer(data=request.data, context={'request': request})
        s.is_valid(raise_exception=True)

        clan = s.save(leader=request.user)
        ClanMembership.objects.create(
            clan=clan, user=request.user, role=ClanMembership.Role.LEADER
        )
        return Response(ClanDetailSerializer(clan, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        clan = self.get_object()
        return Response(
            {'detail': f'"{clan.name}" klaniga qo\'shilish uchun ariza yuboring.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
        if ClanMembership.objects.filter(user=request.user).exists():
            return Response({'detail': 'Allaqachon klanga a\'zosiz.'}, status=400)

        ClanMembership.objects.create(clan=clan, user=request.user)

        # Liderga yangi a'zo haqida bildiruv yuborish
        try:
            from apps.social.models import Notification
            leader_mb = ClanMembership.objects.filter(
                clan=clan, role=ClanMembership.Role.LEADER
            ).select_related('user').first()
            if leader_mb and leader_mb.user != request.user:
                full_name = request.user.get_full_name() or request.user.username
                Notification.objects.create(
                    user       = leader_mb.user,
                    title      = '👥 Yangi a\'zo qo\'shildi!',
                    message    = (
                        f'{full_name} "{clan.name}" klanga qo\'shildi. '
                        f'Hozir klaningizda {clan.memberships.count()} a\'zo bor.'
                    ),
                    notif_type = 'clan',
                    link       = '/clan.html',
                )
        except Exception:
            pass

        return Response({'detail': f'{clan.name} klanga qo\'shildingiz.'})

    @action(detail=True, methods=['post'])
    def leave(self, request, pk=None):
        clan = self.get_object()
        if clan.leader == request.user:
            return Response({'detail': 'Lider klanini tark eta olmaydi. Avval liderni o\'zgartiring.'}, status=400)
        deleted, _ = ClanMembership.objects.filter(clan=clan, user=request.user).delete()
        if not deleted:
            return Response({'detail': 'A\'zolik topilmadi.'}, status=404)

        # Liderga a'zo chiqib ketgani haqida bildiruv yuborish
        try:
            from apps.social.models import Notification
            leader_mb = ClanMembership.objects.filter(
                clan=clan, role=ClanMembership.Role.LEADER
            ).select_related('user').first()
            if leader_mb:
                full_name = request.user.get_full_name() or request.user.username
                Notification.objects.create(
                    user       = leader_mb.user,
                    title      = '👤 A\'zo klanidan chiqdi',
                    message    = (
                        f'{full_name} "{clan.name}" klanidan chiqdi. '
                        f'Hozir klaningizda {clan.memberships.count()} a\'zo qoldi.'
                    ),
                    notif_type = 'clan',
                    link       = '/clan.html',
                )
        except Exception:
            pass

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def chat(self, request, pk=None):
        clan = self.get_object()
        if not ClanMembership.objects.filter(clan=clan, user=request.user).exists():
            return Response({'detail': 'Faqat klan a\'zolari chatni ko\'ra oladi.'}, status=403)
        messages = ClanChat.objects.filter(clan=clan).select_related('user').order_by('created_at')
        return Response(ClanChatSerializer(messages, many=True).data)

    @action(detail=True, methods=['post'], url_path='chat/send')
    def send_message(self, request, pk=None):
        clan = self.get_object()
        if not ClanMembership.objects.filter(clan=clan, user=request.user).exists():
            return Response({'detail': 'Faqat a\'zolar xabar yoza oladi.'}, status=403)

        s = ClanChatCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        msg = s.save(clan=clan, user=request.user)
        return Response(ClanChatSerializer(msg).data, status=status.HTTP_201_CREATED)

    # ── Membership Applications ───────────────────────────────────────────────

    @action(detail=True, methods=['post'])
    def apply(self, request, pk=None):
        """A'zolik arizasi topshirish (2-semestr+ talabalar uchun)."""
        clan = self.get_object()
        user = request.user

        if ClanMembership.objects.filter(user=user).exists():
            return Response({'detail': 'Siz allaqachon klanga a\'zosiz.'}, status=400)

        existing = ClanApplication.objects.filter(
            clan=clan, applicant=user, status=ClanApplication.Status.PENDING
        ).first()
        if existing:
            return Response({'detail': 'Arizangiz allaqachon kutilmoqda.'}, status=400)

        # Avvalgi rad etilgan arizani yangilash (re-apply)
        old = ClanApplication.objects.filter(clan=clan, applicant=user).first()
        if old:
            from django.utils import timezone
            old.status = ClanApplication.Status.PENDING
            old.message = request.data.get('message', '')
            old.reviewed_at = None
            old.created_at  # keep original, just reset status
            ClanApplication.objects.filter(id=old.id).update(
                status=ClanApplication.Status.PENDING,
                message=request.data.get('message', ''),
                reviewed_at=None,
            )
            app = old
        else:
            app = ClanApplication.objects.create(
                clan=clan,
                applicant=user,
                message=request.data.get('message', ''),
            )

        try:
            from apps.social.models import Notification
            full_name = user.get_full_name() or user.username
            if clan.leader:
                Notification.objects.create(
                    user=clan.leader,
                    title='📋 Yangi a\'zolik arizasi',
                    message=f'{full_name} "{clan.name}" klanga qo\'shilishga ariza topshirdi.',
                    notif_type='clan',
                    link='/clan.html',
                )
        except Exception:
            pass

        return Response({'detail': 'Ariza muvaffaqiyatli topshirildi.', 'id': app.id})

    @action(detail=True, methods=['get'])
    def applications(self, request, pk=None):
        """Kutayotgan arizalar ro'yxati (faqat lider/ofitser ko'radi)."""
        clan = self.get_object()
        membership = ClanMembership.objects.filter(clan=clan, user=request.user).first()
        if not membership or membership.role not in [
            ClanMembership.Role.LEADER, ClanMembership.Role.OFFICER
        ]:
            return Response({'detail': 'Ruxsat yo\'q.'}, status=403)

        apps = ClanApplication.objects.filter(
            clan=clan, status=ClanApplication.Status.PENDING
        ).select_related('applicant')

        data = []
        for app in apps:
            u = app.applicant
            avatar_url = None
            try:
                if u.avatar:
                    avatar_url = request.build_absolute_uri(u.avatar.url)
            except Exception:
                pass
            data.append({
                'id':         app.id,
                'user': {
                    'id':        u.id,
                    'username':  u.username,
                    'full_name': u.get_full_name() or u.username,
                    'avatar':    avatar_url,
                },
                'message':    app.message,
                'created_at': app.created_at.isoformat(),
            })
        return Response(data)

    @action(detail=True, methods=['post'], url_path=r'applications/(?P<app_id>\d+)/approve')
    def approve_application(self, request, pk=None, app_id=None):
        """Arizani qabul qilish."""
        from django.shortcuts import get_object_or_404
        from django.utils import timezone

        clan = self.get_object()
        membership = ClanMembership.objects.filter(clan=clan, user=request.user).first()
        if not membership or membership.role not in [
            ClanMembership.Role.LEADER, ClanMembership.Role.OFFICER
        ]:
            return Response({'detail': 'Ruxsat yo\'q.'}, status=403)

        app = get_object_or_404(ClanApplication, id=app_id, clan=clan)
        if app.status != ClanApplication.Status.PENDING:
            return Response({'detail': 'Ariza allaqachon ko\'rib chiqilgan.'}, status=400)

        if ClanMembership.objects.filter(user=app.applicant).exists():
            app.status = ClanApplication.Status.REJECTED
            app.reviewed_at = timezone.now()
            app.save(update_fields=['status', 'reviewed_at'])
            return Response({'detail': 'Talaba boshqa klanga a\'zo. Ariza rad etildi.'}, status=400)

        ClanMembership.objects.create(clan=clan, user=app.applicant)
        app.status = ClanApplication.Status.APPROVED
        app.reviewed_at = timezone.now()
        app.save(update_fields=['status', 'reviewed_at'])

        try:
            from apps.social.models import Notification
            Notification.objects.create(
                user=app.applicant,
                title='🎉 Ariza qabul qilindi!',
                message=f'Tabriklaymiz! Siz "{clan.name}" klanga a\'zo bo\'ldingiz.',
                notif_type='clan',
                link='/clan.html',
            )
        except Exception:
            pass

        return Response({'detail': 'Ariza qabul qilindi. A\'zo qo\'shildi.'})

    @action(detail=True, methods=['post'], url_path=r'applications/(?P<app_id>\d+)/reject')
    def reject_application(self, request, pk=None, app_id=None):
        """Arizani rad etish."""
        from django.shortcuts import get_object_or_404
        from django.utils import timezone

        clan = self.get_object()
        membership = ClanMembership.objects.filter(clan=clan, user=request.user).first()
        if not membership or membership.role not in [
            ClanMembership.Role.LEADER, ClanMembership.Role.OFFICER
        ]:
            return Response({'detail': 'Ruxsat yo\'q.'}, status=403)

        app = get_object_or_404(ClanApplication, id=app_id, clan=clan)
        if app.status != ClanApplication.Status.PENDING:
            return Response({'detail': 'Ariza allaqachon ko\'rib chiqilgan.'}, status=400)

        app.status = ClanApplication.Status.REJECTED
        app.reviewed_at = timezone.now()
        app.save(update_fields=['status', 'reviewed_at'])

        try:
            from apps.social.models import Notification
            Notification.objects.create(
                user=app.applicant,
                title='❌ Ariza rad etildi',
                message=f'"{clan.name}" klani arizangizni rad etdi. Boshqa klanga ariza bering.',
                notif_type='clan',
                link='/clan-leaderboard.html',
            )
        except Exception:
            pass

        return Response({'detail': 'Ariza rad etildi.'})

    @action(detail=True, methods=['get'], url_path='my-application')
    def my_application(self, request, pk=None):
        """Joriy foydalanuvchining ushbu klanga arizasi holati."""
        clan = self.get_object()
        app = ClanApplication.objects.filter(
            clan=clan, applicant=request.user
        ).order_by('-created_at').first()
        if not app:
            return Response({'status': None})
        return Response({
            'status':     app.status,
            'id':         app.id,
            'created_at': app.created_at.isoformat(),
        })

    @action(detail=True, methods=['post'], url_path=r'members/(?P<member_id>\d+)/kick')
    def kick_member(self, request, pk=None, member_id=None):
        """Klan lideri oddiy a'zo/ofitserni klandan chiqaradi."""
        clan = self.get_object()
        actor_membership = ClanMembership.objects.filter(
            clan=clan,
            user=request.user,
            role=ClanMembership.Role.LEADER,
        ).first()
        if not actor_membership:
            return Response({'detail': 'Faqat klan lideri a\'zoni chiqarishi mumkin.'}, status=403)

        target = ClanMembership.objects.filter(clan=clan, user_id=member_id).select_related('user').first()
        if not target:
            return Response({'detail': 'A\'zo topilmadi.'}, status=404)
        if target.user_id == request.user.id:
            return Response({'detail': 'O\'zingizni klandan hayday olmaysiz.'}, status=400)
        if target.role == ClanMembership.Role.LEADER:
            return Response({'detail': 'Klan liderini haydab bo\'lmaydi.'}, status=400)

        removed_user = target.user
        target.delete()

        try:
            from apps.social.models import Notification
            Notification.objects.create(
                user=removed_user,
                title='Klandan chiqarildingiz',
                message=f'Siz "{clan.name}" klanidan chiqarildingiz.',
                notif_type='clan',
                link='/clan-leaderboard.html',
            )
        except Exception:
            pass

        return Response({
            'detail': f'{removed_user.get_full_name() or removed_user.username} klandan chiqarildi.',
            'member_count': clan.memberships.count(),
        })

    @action(detail=True, methods=['get'])
    def report(self, request, pk=None):
        """Klan dashboardi uchun real hisobot: a'zolar, urushlar, kod topshiriqlari."""
        clan = self.get_object()
        is_member = ClanMembership.objects.filter(clan=clan, user=request.user).exists()
        is_admin = getattr(request.user, 'role', None) in ('admin', 'superadmin') or request.user.is_staff
        if not is_member and not is_admin:
            return Response({'detail': 'Faqat klan a\'zolari hisobotni ko\'ra oladi.'}, status=403)

        from django.db.models import Q
        from django.utils import timezone
        from apps.courses.models import Submission
        from apps.users.models import StudentProfile

        memberships = ClanMembership.objects.filter(clan=clan).select_related('user', 'user__student_profile')
        member_ids = list(memberships.values_list('user_id', flat=True))
        profiles = list(StudentProfile.objects.filter(user_id__in=member_ids).select_related('user'))

        total_rating = sum(p.rating_score for p in profiles)
        avg_academic = round(
            sum(float(p.academic_score) for p in profiles) / len(profiles),
            1,
        ) if profiles else 0
        best_streak = max((p.current_streak for p in profiles), default=0)
        top_profile = max(profiles, key=lambda p: p.rating_score, default=None)

        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        submissions_this_month = Submission.objects.filter(
            student_id__in=member_ids,
            submitted_at__gte=month_start,
        ).count()

        wars_qs = ClanWar.objects.filter(Q(clan1=clan) | Q(clan2=clan)).select_related(
            'clan1', 'clan2', 'winner'
        )
        completed_wars = wars_qs.filter(status=ClanWar.Status.COMPLETED)
        wins = completed_wars.filter(winner=clan).count()
        losses = completed_wars.exclude(winner=clan).count()
        scheduled = wars_qs.filter(status=ClanWar.Status.SCHEDULED).count()
        in_progress = wars_qs.filter(status=ClanWar.Status.IN_PROGRESS).count()

        rank = Clan.objects.filter(is_active=True, rating_score__gt=clan.rating_score).count() + 1
        pending_applications = clan.applications.filter(status=ClanApplication.Status.PENDING).count()

        top_member = None
        if top_profile:
            top_member = {
                'id': top_profile.user_id,
                'username': top_profile.user.username,
                'full_name': top_profile.user.get_full_name() or top_profile.user.username,
                'rating_score': top_profile.rating_score,
                'academic_score': float(top_profile.academic_score),
                'level': top_profile.level,
                'current_streak': top_profile.current_streak,
            }

        return Response({
            'clan': {
                'id': clan.id,
                'name': clan.name,
                'tag': clan.tag,
                'rating_score': clan.rating_score,
                'rank': rank,
                'member_count': len(member_ids),
            },
            'members': {
                'count': len(member_ids),
                'total_rating': total_rating,
                'avg_academic_score': avg_academic,
                'best_streak': best_streak,
                'top_member': top_member,
            },
            'submissions': {
                'this_month': submissions_this_month,
            },
            'wars': {
                'total': wars_qs.count(),
                'completed': completed_wars.count(),
                'wins': wins,
                'losses': losses,
                'scheduled': scheduled,
                'in_progress': in_progress,
            },
            'applications': {
                'pending': pending_applications,
            },
            'recent_wars': ClanWarSerializer(
                wars_qs.order_by('-scheduled_at')[:10],
                many=True,
                context={'request': request},
            ).data,
        })


# ─── ClanWar ─────────────────────────────────────────────────────────────────

class ClanWarViewSet(viewsets.ModelViewSet):
    """
    Klanlar urushi.
      create  → lider boshqa klanga challenge yuboradi (status=scheduled)
      accept  → raqib klan lideri qabul qiladi (status=in_progress, started_at=now)
      finish  → g'olibni belgilash, klanlarga ball berish
      cancel  → bekor qilish
    """
    serializer_class   = ClanWarSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends    = [DjangoFilterBackend, OrderingFilter]
    filterset_fields   = ['status', 'war_type']

    def get_queryset(self):
        return ClanWar.objects.select_related('clan1', 'clan2', 'winner').order_by('-scheduled_at')

    def get_serializer_class(self):
        if self.action == 'create':
            return ClanWarCreateSerializer
        return ClanWarSerializer

    def get_permissions(self):
        if self.action in ('create', 'accept', 'finish', 'cancel'):
            return [permissions.IsAuthenticated(), IsStudentOnly()]
        return [permissions.IsAuthenticated()]

    def update(self, request, *args, **kwargs):
        return Response({'detail': 'Klan urushini bevosita tahrirlash mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def partial_update(self, request, *args, **kwargs):
        return Response({'detail': 'Klan urushini bevosita tahrirlash mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        return Response({'detail': 'Klan urushini o\'chirish mumkin emas.'},
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def create(self, request, *args, **kwargs):
        """Lider boshqa klanga challenge yuboradi."""
        # Foydalanuvchi lider bo'lishi kerak
        membership = ClanMembership.objects.filter(
            user=request.user, role=ClanMembership.Role.LEADER
        ).first()
        if not membership:
            return Response({'detail': 'Faqat klan lideri urush boshlay oladi.'}, status=403)

        s = ClanWarCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        opponent_clan = s.validated_data['clan2']
        if membership.clan == opponent_clan:
            return Response({'detail': 'O\'z klangizga challenge yubora olmaysiz.'}, status=400)

        from django.utils import timezone
        war = ClanWar.objects.create(
            clan1        = membership.clan,
            clan2        = opponent_clan,
            war_type     = s.validated_data.get('war_type', ClanWar.WarType.ALGORITHMIC),
            scheduled_at = s.validated_data['scheduled_at'],
            status       = ClanWar.Status.SCHEDULED,
        )

        # Bildiruv — raqib klan lideriga
        try:
            from apps.social.models import Notification
            opp_leader = ClanMembership.objects.filter(
                clan=opponent_clan, role=ClanMembership.Role.LEADER
            ).first()
            if opp_leader:
                Notification.objects.create(
                    user       = opp_leader.user,
                    title      = '⚔️ Klan urushi taklifi!',
                    message    = (
                        f'{membership.clan.name} klani sizga klan urushiga challenge yubordi! '
                        f'Turi: {war.get_war_type_display()}, '
                        f'Sana: {war.scheduled_at.strftime("%d.%m.%Y %H:%M")}'
                    ),
                    notif_type = 'clan',
                    link       = '/clan.html',
                )
        except Exception:
            pass

        return Response(ClanWarSerializer(war).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """Raqib klan lideri urushni qabul qiladi."""
        war = self.get_object()
        if war.status != ClanWar.Status.SCHEDULED:
            return Response({'detail': 'Bu urush qabul qilib bo\'lmaydi.'}, status=400)

        membership = ClanMembership.objects.filter(
            user=request.user, clan=war.clan2, role=ClanMembership.Role.LEADER
        ).first()
        if not membership:
            return Response({'detail': 'Faqat raqib klan lideri qabul qila oladi.'}, status=403)

        from django.utils import timezone
        war.status     = ClanWar.Status.IN_PROGRESS
        war.started_at = timezone.now()
        war.save(update_fields=['status', 'started_at'])
        return Response(ClanWarSerializer(war).data)

    @action(detail=True, methods=['post'])
    def finish(self, request, pk=None):
        """
        Urushni yakunlash va g'olibni belgilash.
        Body: { winner_clan_id: N, clan1_score: X, clan2_score: Y }
        """
        war = self.get_object()
        if war.status != ClanWar.Status.IN_PROGRESS:
            return Response({'detail': 'Urush davom etmayapti.'}, status=400)

        is_leader = ClanMembership.objects.filter(
            user=request.user,
            clan__in=[war.clan1, war.clan2],
            role=ClanMembership.Role.LEADER,
        ).exists()
        if not is_leader:
            return Response({'detail': 'Faqat qatnashuvchi klan lideri urushni yakunlay oladi.'}, status=403)

        winner_id  = request.data.get('winner_clan_id')
        try:
            clan1_score = int(request.data.get('clan1_score', 0))
            clan2_score = int(request.data.get('clan2_score', 0))
        except (TypeError, ValueError):
            return Response({'detail': 'Klan ballari butun son bo\'lishi kerak.'}, status=400)

        try:
            winner_clan = Clan.objects.get(id=winner_id)
        except Clan.DoesNotExist:
            return Response({'detail': 'G\'olib klan topilmadi.'}, status=400)

        if winner_clan not in (war.clan1, war.clan2):
            return Response({'detail': 'G\'olib ushbu urushda qatnashmagan.'}, status=400)

        from django.utils import timezone
        war.winner      = winner_clan
        war.clan1_score = clan1_score
        war.clan2_score = clan2_score
        war.status      = ClanWar.Status.COMPLETED
        war.ended_at    = timezone.now()
        war.save(update_fields=['winner', 'clan1_score', 'clan2_score', 'status', 'ended_at'])

        # G'olib klanning rating balini oshirish (+50)
        reward = 50
        winner_clan.rating_score += reward
        winner_clan.save(update_fields=['rating_score'])

        # Bildiruv — ikkala klan a'zolariga
        try:
            from apps.social.models import Notification
            winner_members = ClanMembership.objects.filter(clan=winner_clan).select_related('user')
            loser_clan     = war.clan2 if winner_clan == war.clan1 else war.clan1
            loser_members  = ClanMembership.objects.filter(clan=loser_clan).select_related('user')

            for m in winner_members:
                Notification.objects.create(
                    user=m.user, title='🏆 Klan urushida g\'alaba!',
                    message=f'{winner_clan.name} klani klan urushida g\'olib chiqdi! +{reward} ball.',
                    notif_type='clan', link='/clan.html',
                )
            for m in loser_members:
                Notification.objects.create(
                    user=m.user, title='⚔️ Klan urushi yakunlandi',
                    message=f'Afsuski, {winner_clan.name} klani g\'olib chiqdi. Qo\'lingizdan kelganini qildingiz!',
                    notif_type='clan', link='/clan.html',
                )
        except Exception:
            pass

        return Response(ClanWarSerializer(war).data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Urushni bekor qilish (faqat scheduled holati)."""
        war = self.get_object()
        if war.status != ClanWar.Status.SCHEDULED:
            return Response({'detail': 'Bekor qilib bo\'lmaydi.'}, status=400)

        # Faqat qatnashuvchi klan liderlari bekor qila oladi
        is_leader = ClanMembership.objects.filter(
            user=request.user,
            clan__in=[war.clan1, war.clan2],
            role=ClanMembership.Role.LEADER,
        ).exists()
        if not is_leader:
            return Response({'detail': 'Faqat klan lideri bekor qila oladi.'}, status=403)

        war.status = ClanWar.Status.CANCELLED
        war.save(update_fields=['status'])
        return Response({'detail': 'Urush bekor qilindi.'})


# ─── Leaderboard ─────────────────────────────────────────────────────────────

class LeaderboardView(generics.ListAPIView):
    """Talabalar reytingi — top 100."""
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request, *args, **kwargs):
        from apps.users.models import StudentProfile, User
        from apps.users.serializers import StudentProfileSerializer

        group_id = request.query_params.get('group')

        if group_id:
            base_qs = StudentProfile.objects.filter(
                user__role=User.Role.STUDENT,
                user__group_memberships__group_id=group_id,
            ).select_related('user')
        else:
            base_qs = StudentProfile.objects.filter(
                user__role=User.Role.STUDENT,
            ).select_related('user')

        total_count = base_qs.count()
        qs = base_qs.order_by('-rating_score')[:100]

        data = StudentProfileSerializer(qs, many=True, context={'request': request}).data
        for i, item in enumerate(data):
            item['rank'] = i + 1
        return Response({'results': data, 'total_count': total_count})


class ClanLeaderboardView(generics.ListAPIView):
    """Klanlar reytingi."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = ClanSerializer

    def get_queryset(self):
        return Clan.objects.filter(is_active=True).order_by('-rating_score')[:50]


# ─── Badge ────────────────────────────────────────────────────────────────────

class BadgeListView(generics.ListAPIView):
    queryset           = Badge.objects.filter(is_active=True)
    serializer_class   = BadgeSerializer
    permission_classes = [permissions.IsAuthenticated]


class MyBadgesView(generics.ListAPIView):
    serializer_class   = UserBadgeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserBadge.objects.filter(user=self.request.user).select_related('badge')


# ─── Equipment / Inventory ────────────────────────────────────────────────────

class InventoryView(generics.ListAPIView):
    """Foydalanuvchining barcha qurol-aslahalari (inventar)."""
    serializer_class   = UserEquipmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class   = None

    def get_queryset(self):
        return UserEquipment.objects.filter(
            user=self.request.user
        ).select_related('equipment').order_by('-acquired_at')


class EquipItemView(generics.GenericAPIView):
    """Qurolni kiyish / yechish."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        action = request.data.get('action', 'equip')  # 'equip' | 'unequip'
        try:
            if action == 'equip':
                ue = UserEquipment.equip(request.user, pk)
            else:
                UserEquipment.unequip(request.user, pk)
                ue = UserEquipment.objects.select_related('equipment').get(id=pk, user=request.user)
            return Response(UserEquipmentSerializer(ue).data)
        except UserEquipment.DoesNotExist:
            return Response({'detail': 'Topilmadi.'}, status=404)


class EquippedBonusView(generics.GenericAPIView):
    """Joriy kiyilgan jihozlar va umumiy bonus."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = UserEquipment.objects.filter(
            user=request.user, is_equipped=True
        ).select_related('equipment')
        attack, defense = UserEquipment.get_equipped_bonuses(request.user)
        return Response({
            'items':   UserEquipmentSerializer(items, many=True).data,
            'total_attack_bonus':  attack,
            'total_defense_bonus': defense,
        })
