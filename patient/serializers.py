from rest_framework import serializers
from accounts.models import Medecin, Patient
from medical.models import Consultation, Ordonnance, FicheMedicale
from billing.models import Facture
# ─── PATIENT PORTAL SERIALIZERS ────────────────────────
class PatientDoctorSerializer(serializers.ModelSerializer):
    fullname = serializers.SerializerMethodField()
    clinique_name = serializers.CharField(source="clinique.name", read_only=True)
    availability = serializers.SerializerMethodField()

    class Meta:
        model = Medecin
        fields = [
            "id",
            "firstname",
            "lastname",
            "fullname",
            "speciality",
            "consultation_fee",
            "experience_years",
            "availability",
            "clinique_name",
        ]

    def get_fullname(self, obj):
        first = (obj.firstname or "").strip()
        last = (obj.lastname or "").strip()
        fullname = f"{first} {last}".strip()
        return fullname or obj.email

    def get_availability(self, obj):
        slots = (
            obj.availabilities
            .filter(is_active=True)
            .order_by('day_of_week', 'start_time')
        )

        formatted = []
        for slot in slots:
            formatted.append({
                "day_of_week": slot.day_of_week,
                "day_label": slot.get_day_of_week_display(),
                "start_time": slot.start_time.strftime('%H:%M'),
                "end_time": slot.end_time.strftime('%H:%M'),
                "duration_per_slot": slot.duration_per_slot,
            })

        return formatted


class PatientAppointmentSerializer(serializers.ModelSerializer):
    doctor = PatientDoctorSerializer(source="medecin", read_only=True)

    class Meta:
        model = Consultation
        fields = [
            "id",
            "date",
            "status",
            "notes",
            "symptoms",
            "diagnosis",
            "duration_minutes",
            "room_number",
            "doctor",
        ]


class OrdonnanceLightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ordonnance
        fields = ["id", "content", "pdf_url", "created_at", "valid_until"]


class PatientOrdonnanceSerializer(serializers.ModelSerializer):
    doctor = PatientDoctorSerializer(source="consultation.medecin", read_only=True)
    consultation_date = serializers.DateTimeField(source="consultation.date", read_only=True)

    class Meta:
        model = Ordonnance
        fields = [
            "id",
            "consultation_date",
            "doctor",
            "content",
            "pdf_url",
            "valid_until",
            "created_at",
        ]


class FicheMedicaleSerializer(serializers.ModelSerializer):
    class Meta:
        model = FicheMedicale
        exclude = ["patient"]


class PatientProfileSerializer(serializers.ModelSerializer):
    fiche_medicale = FicheMedicaleSerializer(read_only=True)

    class Meta:
        model = Patient
        fields = [
            "id",
            "email",
            "firstname",
            "lastname",
            "phone",
            "gender",
            "address",
            "date_of_birth",
            "blood_type",
            "emergency_contact",
            "insurance_provider",
            "insurance_number",
            "fiche_medicale",
        ]


class FactureSerializer(serializers.ModelSerializer):
    consultation_date = serializers.DateTimeField(source="consultation.date", read_only=True)
    doctor_fullname = serializers.SerializerMethodField()

    class Meta:
        model = Facture
        fields = [
            "id",
            "amount",
            "status",
            "created_at",
            "payment_date",
            "payment_method",
            "description",
            "consultation_date",
            "doctor_fullname",
        ]

    def get_doctor_fullname(self, obj):
        medecin = getattr(obj.consultation, "medecin", None)
        if not medecin:
            return None
        first = (medecin.firstname or "").strip()
        last = (medecin.lastname or "").strip()
        full = f"{first} {last}".strip()
        return full or medecin.email