from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from accounts.models import InternProfile, SupervisorProfile, User
from accounts.permissions import IsAdminOrCoordinator, IsAdministrator
from accounts.protected import ProtectedDestroyMixin
from accounts.serializers import (
    InternSelfSerializer,
    InternSerializer,
    InternWriteSerializer,
    RoleTokenSerializer,
    SupervisorSerializer,
    SupervisorWriteSerializer,
    UserSerializer,
)


class LoginView(TokenObtainPairView):
    serializer_class = RoleTokenSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = UserSerializer(request.user).data
        intern = InternProfile.objects.filter(user=request.user).first()
        supervisor = SupervisorProfile.objects.select_related("organization").filter(user=request.user).first()
        data["intern_profile"] = InternSerializer(intern).data if intern else None
        data["supervisor_profile"] = SupervisorSerializer(supervisor).data if supervisor else None
        return Response(data)


class InternViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = InternProfile.objects.select_related("user")
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action == "create":
            return [IsAdminOrCoordinator()]
        if self.action == "destroy":
            return [IsAdministrator()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "create":
            return InternWriteSerializer
        if getattr(self.request.user, "role", None) == User.Role.INTERN:
            return InternSelfSerializer
        return InternSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        if user.role == User.Role.INTERN:
            queryset = queryset.filter(user=user)
        elif user.role == User.Role.SUPERVISOR:
            queryset = queryset.filter(placements__supervisor__user=user).distinct()
        elif user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            return queryset.none()
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(student_id__icontains=search) | queryset.filter(
                user__first_name__icontains=search
            ) | queryset.filter(user__last_name__icontains=search) | queryset.filter(course__icontains=search)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        intern = serializer.save()
        return Response(InternSerializer(intern).data, status=201)

    def perform_destroy(self, instance):
        instance.user.delete()


class SupervisorViewSet(ProtectedDestroyMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    queryset = SupervisorProfile.objects.select_related("user", "organization")
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        if self.action == "create":
            return [IsAdminOrCoordinator()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "create":
            return SupervisorWriteSerializer
        return SupervisorSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        if user.role == User.Role.SUPERVISOR:
            queryset = queryset.filter(user=user)
        elif user.role == User.Role.INTERN:
            queryset = queryset.filter(placements__intern__user=user).distinct()
        elif user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            return queryset.none()
        organization = self.request.query_params.get("organization")
        if organization:
            queryset = queryset.filter(organization_id=organization)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        supervisor = serializer.save()
        return Response(SupervisorSerializer(supervisor).data, status=201)
