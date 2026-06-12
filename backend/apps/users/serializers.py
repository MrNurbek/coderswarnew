from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User, Group, GroupMembership, StudentProfile, TeacherProfile, OTPCode


# ─── Token ───────────────────────────────────────────────────────────────────

class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    """JWT tokeniga qo'shimcha claim'lar qo'shish."""

    def validate(self, attrs):
        data = super().validate(attrs)
        if not self.user.is_verified and not self.user.is_superuser:
            raise serializers.ValidationError('Email tasdiqlanmagan. Avval OTP kodni tasdiqlang.')
        return data

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role']       = user.role
        token['full_name']  = user.get_full_name()
        token['is_verified'] = user.is_verified
        return token


# ─── Auth ────────────────────────────────────────────────────────────────────

class RegisterSerializer(serializers.ModelSerializer):
    password  = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, label='Parolni tasdiqlang')

    class Meta:
        model  = User
        fields = ('username', 'email', 'first_name', 'last_name', 'password', 'password2')

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password2'):
            raise serializers.ValidationError({'password': 'Parollar mos kelmadi.'})
        return attrs

    def create(self, validated_data):
        # role frontend/API dan qabul qilinmaydi — har doim student
        validated_data['role'] = User.Role.STUDENT
        user = User.objects.create_user(**validated_data)
        StudentProfile.objects.create(user=user)
        return user


class OTPVerifySerializer(serializers.Serializer):
    email = serializers.EmailField()
    code  = serializers.CharField(max_length=6)


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    email        = serializers.EmailField()
    code         = serializers.CharField(max_length=6)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])


# ─── User ────────────────────────────────────────────────────────────────────

class UserMiniSerializer(serializers.ModelSerializer):
    """Kichik ma'lumot — boshqa serializer'larda ishlatiladi."""
    full_name = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = ('id', 'username', 'full_name', 'avatar', 'role')

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class StudentProfileSerializer(serializers.ModelSerializer):
    user                   = UserMiniSerializer(read_only=True)
    level_pct              = serializers.SerializerMethodField()
    mo_avg                 = serializers.SerializerMethodField()
    ko_avg                 = serializers.SerializerMethodField()
    fa_avg                 = serializers.SerializerMethodField()
    re_avg                 = serializers.SerializerMethodField()
    completed_topics_count = serializers.SerializerMethodField()
    group_year             = serializers.SerializerMethodField()

    class Meta:
        model  = StudentProfile
        fields = (
            'user', 'character', 'diagnostic_completed', 'level', 'rating_score', 'academic_score',
            'current_streak', 'max_streak', 'last_active', 'updated_at', 'level_pct',
            'mo_avg', 'ko_avg', 'fa_avg', 're_avg', 'completed_topics_count',
            'group_year',
        )
        read_only_fields = ('rating_score', 'academic_score', 'level', 'updated_at', 'diagnostic_completed')

    def _score_stats(self, obj):
        """1 ta DB query bilan barcha mezon o'rtachalarini olish (instance-cache'd)."""
        if not hasattr(obj, '_mezon_stats'):
            from apps.courses.models import TopicScore
            from django.db.models import Avg, Count
            obj._mezon_stats = TopicScore.objects.filter(
                student=obj.user, is_completed=True
            ).aggregate(
                cnt       = Count('id'),
                mo        = Avg('mo_score'),
                ko        = Avg('ko_score'),
                fa_auto   = Avg('fa_score'),
                fa_proj   = Avg('fa_project_score'),
                re_auto   = Avg('re_score'),
                re_peer   = Avg('re_peer_score'),
            )
        return obj._mezon_stats

    def get_level_pct(self, obj):
        """Hozirgi darajadagi taraqqiyot foizi (0–100)."""
        lo, hi = StudentProfile.LEVEL_THRESHOLDS.get(obj.level, (0, 300))
        span = hi - lo
        if span == 0:
            return 100
        return min(100, round((obj.rating_score - lo) / span * 100))

    def get_mo_avg(self, obj):
        return round(float(self._score_stats(obj)['mo'] or 0), 1)

    def get_ko_avg(self, obj):
        return round(float(self._score_stats(obj)['ko'] or 0), 1)

    def get_fa_avg(self, obj):
        s = self._score_stats(obj)
        return round(float((s['fa_auto'] or 0) + (s['fa_proj'] or 0)), 1)

    def get_re_avg(self, obj):
        s = self._score_stats(obj)
        return round(float((s['re_auto'] or 0) + (s['re_peer'] or 0)), 1)

    def get_completed_topics_count(self, obj):
        return self._score_stats(obj)['cnt'] or 0

    def get_group_year(self, obj):
        """Talaba guruhining kursi (1, 2, 3...). Guruh topilmasa None."""
        membership = obj.user.group_memberships.select_related('group').first()
        return membership.group.year if membership else None


class TeacherProfileSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)

    class Meta:
        model  = TeacherProfile
        fields = ('user', 'department', 'university', 'title')


class UserDetailSerializer(serializers.ModelSerializer):
    """To'liq profil (o'zini ko'rishi va tahrirlashi uchun)."""
    student_profile = StudentProfileSerializer(read_only=True)
    teacher_profile = TeacherProfileSerializer(read_only=True)
    full_name       = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name', 'full_name',
            'role', 'phone', 'bio', 'avatar', 'is_verified', 'created_at', 'updated_at',
            'student_profile', 'teacher_profile',
        )
        read_only_fields = ('id', 'role', 'is_verified', 'created_at', 'updated_at')

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


# ─── Group ───────────────────────────────────────────────────────────────────

class AdminUserSerializer(serializers.ModelSerializer):
    """Admin panel uchun foydalanuvchi ro'yxati va yaratish/tahrirlash."""
    full_name            = serializers.SerializerMethodField()
    password             = serializers.CharField(write_only=True, required=False, validators=[validate_password])
    password2            = serializers.CharField(write_only=True, required=False, label='Parolni tasdiqlang')
    rating_score         = serializers.SerializerMethodField()
    academic_score       = serializers.SerializerMethodField()
    level                = serializers.SerializerMethodField()
    diagnostic_completed = serializers.SerializerMethodField()
    group_year           = serializers.SerializerMethodField()
    department           = serializers.SerializerMethodField()
    university           = serializers.SerializerMethodField()
    title                = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name', 'full_name',
            'role', 'phone', 'bio', 'avatar', 'is_active', 'is_verified',
            'date_joined', 'created_at', 'updated_at',
            'rating_score', 'academic_score', 'level', 'diagnostic_completed',
            'group_year', 'department', 'university', 'title',
            'password', 'password2',
        )
        read_only_fields = ('id', 'date_joined', 'created_at', 'updated_at')

    def validate(self, attrs):
        password  = attrs.get('password')
        password2 = attrs.pop('password2', None)

        if self.instance is None and not password:
            raise serializers.ValidationError({'password': 'Parol majburiy.'})
        if password or password2:
            if password != password2:
                raise serializers.ValidationError({'password': 'Parollar mos kelmadi.'})

        role = attrs.get('role')
        if role == User.Role.SUPERADMIN:
            raise serializers.ValidationError({'role': 'Superadmin rolini paneldan yaratib bo\'lmaydi.'})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        validated_data.setdefault('role', User.Role.STUDENT)
        validated_data.setdefault('is_verified', True)
        user = User.objects.create_user(password=password, **validated_data)
        self._ensure_role_profile(user)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        self._ensure_role_profile(instance)
        return instance

    @staticmethod
    def _ensure_role_profile(user):
        if user.role == User.Role.STUDENT:
            StudentProfile.objects.get_or_create(user=user)
        elif user.role == User.Role.TEACHER:
            TeacherProfile.objects.get_or_create(user=user)

    @staticmethod
    def _student_profile(obj):
        try:
            return obj.student_profile
        except StudentProfile.DoesNotExist:
            return None

    @staticmethod
    def _teacher_profile(obj):
        try:
            return obj.teacher_profile
        except TeacherProfile.DoesNotExist:
            return None

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username

    def get_rating_score(self, obj):
        profile = self._student_profile(obj)
        return profile.rating_score if profile else 0

    def get_academic_score(self, obj):
        profile = self._student_profile(obj)
        return profile.academic_score if profile else 0

    def get_level(self, obj):
        profile = self._student_profile(obj)
        return profile.level if profile else None

    def get_diagnostic_completed(self, obj):
        profile = self._student_profile(obj)
        return profile.diagnostic_completed if profile else False

    def get_group_year(self, obj):
        membership = obj.group_memberships.select_related('group').first()
        return membership.group.year if membership else None

    def get_department(self, obj):
        profile = self._teacher_profile(obj)
        return profile.department if profile else ''

    def get_university(self, obj):
        profile = self._teacher_profile(obj)
        return profile.university if profile else ''

    def get_title(self, obj):
        profile = self._teacher_profile(obj)
        return profile.title if profile else ''


class GroupSerializer(serializers.ModelSerializer):
    teacher      = UserMiniSerializer(read_only=True)
    teacher_id   = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.TEACHER),
        source='teacher', write_only=True, required=False, allow_null=True,
    )
    member_count = serializers.SerializerMethodField()

    class Meta:
        model  = Group
        fields = ('id', 'name', 'code', 'teacher', 'teacher_id', 'year', 'faculty',
                  'member_count', 'created_at')
        read_only_fields = ('id', 'created_at')

    def get_member_count(self, obj):
        return obj.memberships.count()


class GroupMembershipSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    group   = GroupSerializer(read_only=True)

    class Meta:
        model  = GroupMembership
        fields = ('id', 'student', 'group', 'joined_at')
        read_only_fields = ('id', 'joined_at')
