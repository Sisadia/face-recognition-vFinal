from django.contrib.auth.models import User
from django.db import models
from django.db import models
from Course.models import Course_m

# Create your models here.

class Faculty(models.Model):
    id = models.AutoField(primary_key=True)
    faculty_name = models.CharField(max_length=100)
    course_name = models.CharField(max_length=200, null=True, blank=True)
    semester_name = models.CharField(max_length=100)

    class Meta:
        db_table = 'faculty'