from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from accounts.models import InternProfile, SupervisorProfile, User


class RoleTokenSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["name"] = user.display_name
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["role"] = self.user.role
        data["name"] = self.user.display_name
        return data


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="display_name", read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "full_name", "role", "phone"]


class InternSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.CharField(source="user.display_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = InternProfile
        fields = [
            "id",
            "user_id",
            "username",
            "full_name",
            "email",
            "student_id",
            "course",
            "year_level",
            "department",
            "required_hours",
            "phone",
            "address",
        ]


class InternSelfSerializer(InternSerializer):
    class Meta(InternSerializer.Meta):
        read_only_fields = [
            "student_id",
            "course",
            "year_level",
            "department",
            "required_hours",
        ]


class InternWriteSerializer(serializers.ModelSerializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    email = serializers.EmailField(required=False, allow_blank=True)

    class Meta:
        model = InternProfile
        fields = [
            "username",
            "password",
            "first_name",
            "last_name",
            "email",
            "student_id",
            "course",
            "year_level",
            "department",
            "required_hours",
            "phone",
            "address",
        ]

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data.pop("username"),
            password=validated_data.pop("password"),
            first_name=validated_data.pop("first_name"),
            last_name=validated_data.pop("last_name"),
            email=validated_data.pop("email", ""),
            role=User.Role.INTERN,
        )
        return InternProfile.objects.create(user=user, **validated_data)


class SupervisorSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.CharField(source="user.display_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = SupervisorProfile
        fields = [
            "id",
            "user_id",
            "username",
            "full_name",
            "email",
            "organization",
            "organization_name",
            "position",
            "phone",
        ]


class SupervisorWriteSerializer(serializers.ModelSerializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    email = serializers.EmailField(required=False, allow_blank=True)

    class Meta:
        model = SupervisorProfile
        fields = [
            "username",
            "password",
            "first_name",
            "last_name",
            "email",
            "organization",
            "position",
            "phone",
        ]

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data.pop("username"),
            password=validated_data.pop("password"),
            first_name=validated_data.pop("first_name"),
            last_name=validated_data.pop("last_name"),
            email=validated_data.pop("email", ""),
            role=User.Role.SUPERVISOR,
        )
        return SupervisorProfile.objects.create(user=user, **validated_data)
