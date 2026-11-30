from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.models import User
from accounts.permissions import IsAdminOrCoordinator
from accounts.protected import ProtectedDestroyMixin
from organizations.models import Organization, OrganizationSite
from organizations.serializers import OrganizationSerializer, OrganizationSiteSerializer
from placements.services import visible_placements


class OrganizationViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAdminOrCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        if user.role == User.Role.SUPERVISOR:
            queryset = queryset.filter(supervisors__user=user)
        elif user.role == User.Role.INTERN:
            queryset = queryset.filter(placements__intern__user=user).distinct()
        elif user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            return queryset.none()
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(name__icontains=search)
        approved = self.request.query_params.get("is_approved")
        if approved in {"true", "false"}:
            queryset = queryset.filter(is_approved=approved == "true")
        return queryset


class OrganizationSiteViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = OrganizationSite.objects.select_related("organization")
    serializer_class = OrganizationSiteSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAdminOrCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        if user.role in {User.Role.INTERN, User.Role.SUPERVISOR}:
            organization_ids = visible_placements(user).values_list("organization_id", flat=True)
            queryset = queryset.filter(organization_id__in=organization_ids)
        elif user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            return queryset.none()
        organization = self.request.query_params.get("organization")
        if organization:
            queryset = queryset.filter(organization_id=organization)
        return queryset
