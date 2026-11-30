from rest_framework import serializers

from organizations.models import Organization, OrganizationSite


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "industry",
            "description",
            "address",
            "contact_person",
            "contact_email",
            "contact_phone",
            "is_approved",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class OrganizationSiteSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = OrganizationSite
        fields = [
            "id",
            "organization",
            "organization_name",
            "name",
            "address",
            "latitude",
            "longitude",
            "contact_person",
            "contact_phone",
        ]
