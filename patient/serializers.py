from rest_framework import serializers
from accounts.models import Medecin, Patient
from appointment.models import Appointment
from medical.models import MedicalRecord
from billing.models import Invoice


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
        model = Appointment
        fields = [
            "id",
            "date",
            "status",
            "motif",
            "notes",
            "doctor",
        ]


class PatientOrdonnanceSerializer(serializers.ModelSerializer):
    doctor = PatientDoctorSerializer(source="medecin", read_only=True)
    appointment_date = serializers.DateTimeField(source="date", read_only=True)
    content = serializers.SerializerMethodField()
    pdf_url = serializers.SerializerMethodField()
    valid_until = serializers.SerializerMethodField()

    class Meta:
        model = MedicalRecord
        fields = [
            "id",
            "appointment_date",
            "doctor",
            "content",
            "pdf_url",
            "valid_until",
            "created_at",
        ]

    def get_content(self, obj):
        return getattr(obj, "ordonnance", "")

    def get_pdf_url(self, obj):
        return None

    def get_valid_until(self, obj):
        return None


class PatientProfileSerializer(serializers.ModelSerializer):
    fiche_medicale = serializers.SerializerMethodField()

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

    def get_fiche_medicale(self, obj):
        record = (
            MedicalRecord.objects
            .filter(patient=obj)
            .order_by('-date')
            .first()
        )
        if not record:
            return None

        return {
            "taille": getattr(record, "taille", None),
            "poids": getattr(record, "poids", None),
            "allergies": "",
            "antecedents_medicaux": "",
            "groupe_sanguin": obj.blood_type,
            "notes": getattr(record, "notes", ""),
            "updated_at": getattr(record, "updated_at", None),
        }


class PatientInvoiceSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(
        source="montant_ttc", max_digits=10, decimal_places=2, read_only=True
    )
    payment_date = serializers.DateField(
        source="date_echeance", allow_null=True, read_only=True
    )
    payment_method = serializers.SerializerMethodField()
    appointment_date = serializers.SerializerMethodField()
    doctor_fullname = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "amount",
            "status",
            "created_at",
            "payment_date",
            "payment_method",
            "description",
            "appointment_date",
            "doctor_fullname",
        ]

    def get_payment_method(self, obj):
        return None

    def get_appointment_date(self, obj):
        return None

    def get_doctor_fullname(self, obj):
        return None
