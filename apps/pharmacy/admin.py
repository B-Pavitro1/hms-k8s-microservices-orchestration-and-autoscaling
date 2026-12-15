from django.contrib import admin

from apps.pharmacy.models import Medicine, MedicineDispense, Prescription

admin.site.register(Medicine)
admin.site.register(Prescription)
admin.site.register(MedicineDispense)
