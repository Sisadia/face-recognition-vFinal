from django.contrib.auth.models import User
from django.db import models

# Create your models here.

class Course_m(models.Model):
    course_id = models.AutoField(primary_key=True)
    course_name = models.CharField(max_length=200, unique=True, null=True, blank=False)
    course_code = models.CharField(max_length=10, unique=True, null=True, blank=False)
    semester_name = models.CharField(max_length=10,blank=False, null=True)
    
    def __str__(self):
        return self.course_name

    class Meta:
        db_table = 'course_m'

