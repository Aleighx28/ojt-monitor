from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accomplishments.models import Accomplishment, Attachment
from accomplishments.serializers import AccomplishmentSerializer, AttachmentSerializer, AttachmentUploadSerializer
from accounts.models import User
from attendance.serializers import DecisionSerializer
from attendance.views import assert_can_validate
from placements.services import visible_placements


class AccomplishmentViewSet(viewsets.ModelViewSet):
    serializer_class = AccomplishmentSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        queryset = (
            Accomplishment.objects.select_related(
                "placement__intern__user",
                "placement__supervisor__user",
                "validated_by",
            )
            .prefetch_related("attachments")
            .filter(placement__in=visible_placements(self.request.user))
        )
        placement = self.request.query_params.get("placement")
        status_value = self.request.query_params.get("status")
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        if placement:
            queryset = queryset.filter(placement_id=placement)
        if status_value:
            queryset = queryset.filter(status=status_value)
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        return queryset

    def get_permissions(self):
        return [IsAuthenticated()]

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def attachments(self, request, pk=None):
        accomplishment = self.get_object()
        user = request.user
        if user.role == User.Role.INTERN:
            if accomplishment.placement.intern.user_id != user.id:
                return Response({"detail": "You can only attach files to your own report."}, status=403)
            if accomplishment.status != Accomplishment.Status.PENDING:
                return Response({"detail": "Files can only be added while the report is pending."}, status=400)
        elif user.role == User.Role.SUPERVISOR:
            return Response({"detail": "Supervisors review reports instead of uploading files."}, status=403)
        elif user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            return Response({"detail": "You cannot upload files."}, status=403)

        upload = AttachmentUploadSerializer(data=request.data)
        upload.is_valid(raise_exception=True)
        stored = upload.validated_data["file"]
        attachment = Attachment.objects.create(
            accomplishment=accomplishment,
            file=stored,
            original_name=stored.name,
        )
        return Response(AttachmentSerializer(attachment, context={"request": request}).data, status=201)

    @action(detail=True, methods=["post"])
    def validate(self, request, pk=None):
        record = self.get_object()
        assert_can_validate(request.user, record.placement)
        decision = DecisionSerializer(data=request.data)
        decision.is_valid(raise_exception=True)
        record.status = decision.validated_data["status"]
        record.supervisor_remarks = decision.validated_data.get("remarks", "")
        record.validated_by = request.user
        record.validated_at = timezone.now()
        record.save()
        return Response(self.get_serializer(record).data)
