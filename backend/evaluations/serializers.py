from rest_framework import serializers

from accounts.models import User
from evaluations.models import Evaluation


class EvaluationSerializer(serializers.ModelSerializer):
    intern_name = serializers.CharField(source="placement.intern.user.display_name", read_only=True)
    supervisor_name = serializers.CharField(source="supervisor.user.display_name", read_only=True)
    overall_rating = serializers.DecimalField(max_digits=3, decimal_places=2, read_only=True)

    class Meta:
        model = Evaluation
        fields = [
            "id",
            "placement",
            "intern_name",
            "supervisor",
            "supervisor_name",
            "technical_skill",
            "work_attitude",
            "punctuality",
            "communication",
            "initiative",
            "overall_rating",
            "comments",
            "final_assessment",
            "is_final",
            "submitted_at",
            "updated_at",
        ]
        read_only_fields = ["supervisor", "supervisor_name", "overall_rating", "submitted_at", "updated_at"]

    def validate(self, attrs):
        user = self.context["request"].user
        placement = attrs.get("placement") or getattr(self.instance, "placement", None)
        if placement is None:
            raise serializers.ValidationError({"placement": "Placement is required."})
        if user.role == User.Role.SUPERVISOR:
            if placement.supervisor.user_id != user.id:
                raise serializers.ValidationError({"placement": "You can only evaluate interns assigned to you."})
        elif user.role != User.Role.ADMINISTRATOR:
            raise serializers.ValidationError("Only the assigned supervisor can submit an evaluation.")

        is_final = attrs.get("is_final", getattr(self.instance, "is_final", False))
        if is_final:
            existing = Evaluation.objects.filter(placement=placement, is_final=True)
            if self.instance:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                raise serializers.ValidationError({"is_final": "This placement already has a final evaluation."})
        return attrs

    def create(self, validated_data):
        placement = validated_data["placement"]
        validated_data["supervisor"] = placement.supervisor
        return super().create(validated_data)
