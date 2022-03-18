import datetime
from decimal import Decimal
import os
from time import timezone
from django.contrib.auth.models import User
from django.db import models
from Course.models import Course_m

# Create your models here.

# def filepath(request, filename):
#     old_filename = filename
#     timeNow = datetime.datetime.now().strftime('%Y%m%d%H:%M:%S')
#     filename = "%s%s" % (timeNow, old_filename)
#     return os.path.join('uploads/', filename)

class ExtendedUser(models.Model):
    user_role = models.CharField(max_length=20,null=True, blank=True)
    name = models.CharField(max_length=30)
    email = models.EmailField(max_length=50, unique=True, error_messages = {"email": "Please Enter Valid Email!!"})
    course_name = models.CharField(max_length=30, null=True, blank=True)
    semester_name = models.CharField(max_length=30, null=True, blank=True)
    user = models.OneToOneField(User,on_delete = models.CASCADE)
    image = models.ImageField(null=True)
    student_id = models.CharField(max_length=30,blank=True, null=True)


    def __str__(self):
        return self.name

    class Meta:
        db_table = 'extendeduser'
        

class Attendance(models.Model):
    attendance_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(ExtendedUser, on_delete=models.CASCADE)
    time = models.DateTimeField()

    class Meta:
        db_table = 'attendancetable'


class CourseAttendance(models.Model):
    id = models.AutoField(primary_key=True)
    student = models.ForeignKey(ExtendedUser, on_delete=models.CASCADE)
    course = models.ForeignKey(Course_m, on_delete=models.CASCADE)
    time = models.DateTimeField()


    class Meta:
        db_table = 'courseattendancetable'