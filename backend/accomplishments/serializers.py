import os

from django.conf import settings
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from accomplishments.models import Accomplishment, Attachment
from accounts.models import User
from placements.models import Placement


class AttachmentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Attachment
        fields = ["id", "original_name", "file_url", "uploaded_at"]

    def get_file_url(self, obj):
        request = self.context.get("request")
        if not obj.file:
            return ""
        if request:
            return request.build_absolute_uri(obj.file.url)
        return obj.file.url


class AccomplishmentSerializer(serializers.ModelSerializer):
    intern_name = serializers.CharField(source="placement.intern.user.display_name", read_only=True)
    validated_by_name = serializers.SerializerMethodField()
    attachments = AttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = Accomplishment
        fields = [
            "id",
            "placement",
            "intern_name",
            "date",
            "activities",
            "narrative",
            "status",
            "supervisor_remarks",
            "validated_by_name",
            "validated_at",
            "attachments",
        ]
        read_only_fields = ["status", "supervisor_remarks", "validated_by_name", "validated_at", "attachments"]
        extra_kwargs = {"placement": {"required": False}}
        validators = []

    def get_validated_by_name(self, obj):
        if obj.validated_by_id:
            return obj.validated_by.display_name
        return ""

    def validate(self, attrs):
        user = self.context["request"].user
        placement = attrs.get("placement") or getattr(self.instance, "placement", None)
        if placement is None and user.role == User.Role.INTERN:
            active = list(Placement.objects.filter(intern__user=user, status=Placement.Status.ACTIVE)[:2])
            if len(active) != 1:
                raise serializers.ValidationError({"placement": "Select an active placement."})
            placement = active[0]
            attrs["placement"] = placement
        if placement is None:
            raise serializers.ValidationError({"placement": "Placement is required."})

        if user.role == User.Role.INTERN:
            if placement.intern.user_id != user.id:
                raise serializers.ValidationError({"placement": "You can only submit your own accomplishment."})
            if placement.status != Placement.Status.ACTIVE:
                raise serializers.ValidationError({"placement": "Submissions are accepted only for an active placement."})
            if self.instance and self.instance.status != Accomplishment.Status.PENDING:
                raise serializers.ValidationError("A validated accomplishment can no longer be edited.")
        elif user.role == User.Role.SUPERVISOR:
            raise serializers.ValidationError("Supervisors review accomplishments instead of editing them.")
        elif user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            raise PermissionDenied("You cannot edit accomplishments.")

        day = attrs.get("date", getattr(self.instance, "date", None))
        if day and (day < placement.start_date or day > placement.end_date):
            raise serializers.ValidationError({"date": "The date must fall within the placement period."})
        duplicate = Accomplishment.objects.filter(placement=placement, date=day)
        if self.instance:
            duplicate = duplicate.exclude(pk=self.instance.pk)
        if day and duplicate.exists():
            raise serializers.ValidationError({"date": "An accomplishment for this date already exists."})
        return attrs


class AttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, upload):
        extension = os.path.splitext(upload.name)[1].lower()
        if extension not in settings.ALLOWED_ATTACHMENT_EXTENSIONS:
            raise serializers.ValidationError("Allowed files are PDF, PNG, JPG, DOC, and DOCX.")
        if upload.size > settings.MAX_UPLOAD_BYTES:
            raise serializers.ValidationError(f"File must be {settings.MAX_UPLOAD_MB} MB or smaller.")
        return upload
