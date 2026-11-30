from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.models import User
from accounts.permissions import IsSupervisorOrAdministrator
from evaluations.models import Evaluation
from evaluations.serializers import EvaluationSerializer
from placements.services import visible_placements


class EvaluationViewSet(viewsets.ModelViewSet):
    serializer_class = EvaluationSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update"}:
            return [IsSupervisorOrAdministrator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Evaluation.objects.select_related(
            "placement__intern__user",
            "supervisor__user",
            "placement__organization",
        ).filter(placement__in=visible_placements(self.request.user))
        placement = self.request.query_params.get("placement")
        if placement:
            queryset = queryset.filter(placement_id=placement)
        if self.request.query_params.get("is_final") in {"true", "false"}:
            queryset = queryset.filter(is_final=self.request.query_params.get("is_final") == "true")
        return queryset
