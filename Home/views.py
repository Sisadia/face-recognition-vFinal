from http.client import responses
from itertools import count
from turtle import st
from warnings import filters
import cv2
from cv2 import VideoCapture
from django.shortcuts import render,redirect
from Accounts.models import ExtendedUser, Attendance,CourseAttendance
from django.shortcuts import get_object_or_404, render
from django.conf import settings
import numpy as np
import face_recognition
from Attendance.filters import AttendanceFilter
from Course.models import Course_m

from django.utils import timezone

def home(request):
    return render(request,'Home/homedashboard.html', {
        "CourseData": Course_m.objects.all()
    })

def report(request):
    courseid=request.GET.get('course_id')
    stdid=request.GET.get('student_id')
    if stdid and courseid:
        attendanceData = CourseAttendance.objects.filter(student_id = stdid, course_id = courseid)
    elif stdid:
        attendanceData = CourseAttendance.objects.filter(student_id = stdid)
    elif courseid:
        attendanceData = CourseAttendance.objects.filter(course_id = courseid)
    else:
        attendanceData = CourseAttendance.objects.all()

    return render(request,'Home/report.html', {
        "courses": Course_m.objects.all(),
        "students": ExtendedUser.objects.filter(user_role__isnull = True),
        "attendanceData": attendanceData
    })

def markAttendance(std_id , course_id):
    stds = get_object_or_404(ExtendedUser, id = std_id)
    courseobj = get_object_or_404(Course_m, course_id = course_id)
    attd = CourseAttendance(student = stds, course=courseobj,time = timezone.now())
    # print(timezone.now())
    print(course_id, stds, courseobj)
    attd.save()

def getAllStudentsInfo():
    students = ExtendedUser.objects.all()
    studentList = []
    for obj in students:
        if not obj.image:
            continue
        stdObj = {"name": obj.name, "id": obj.id, "image": obj.image}
        studentList.append(stdObj)
    # print(studentList)
    return studentList

def getImageUrl(imgUrl):
    # print(str(imgUrl.url).split('/'))
    return str(settings.BASE_DIR).replace("\\","/") + "/" + str(imgUrl.url).split('/')[1] + "/"+ str(imgUrl.url).split('/')[3]


def findEncodings(studentsInfo):
    encodeList = []
    for std in studentsInfo:
        if not std["image"]:
            continue
        img = cv2.imread(getImageUrl(std["image"]))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        encode = face_recognition.face_encodings(img)[0]
        encodeList.append(encode)
    # print(len(encodeList))
    return encodeList

def isAttendanceGiven(std_id, courseId):
    obj = CourseAttendance.objects.filter(student_id = std_id, course_id = courseId)
    # print(obj)
    if obj:
        return True
    return False


def openCamera(request):
    if request.method == 'GET':
        courseid=request.GET.get('course_id')
        print(courseid)
        video = cv2.VideoCapture(0)
        studentInfoList = getAllStudentsInfo()
        encodeListKnown = findEncodings(studentInfoList)
        
        while True:
            ret, frame = video.read()
            imgS = cv2.resize(frame, (0, 0), None, 0.25, 0.25)
            imgS = cv2.cvtColor(imgS, cv2.COLOR_BGR2RGB)
            facesCurFrame = face_recognition.face_locations(imgS)
            encodesCurFrame = face_recognition.face_encodings(imgS, facesCurFrame)
            
            for encodeFace, faceLoc in zip(encodesCurFrame, facesCurFrame):
                matches = face_recognition.compare_faces(encodeListKnown, encodeFace)
                faceDis = face_recognition.face_distance(encodeListKnown, encodeFace)
                matchIndex = np.argmin(faceDis)
                print(matchIndex)
                y1, x2, y2, x1 = faceLoc
                y1, x2, y2, x1 = y1 * 4, x2 * 4, y2 * 4, x1 * 4
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.rectangle(frame, (x1, y2 - 35), (x2, y2), (0, 255, 0), cv2.FILLED)
                cv2.putText(frame, studentInfoList[matchIndex]["name"].upper(), (x1 + 6, y2 - 6), cv2.FONT_HERSHEY_COMPLEX, 1, (255, 255, 255), 2)

                if not isAttendanceGiven(studentInfoList[matchIndex]["id"], courseid):
                    # print(studentInfoList[matchIndex]["id"])
                    # print(studentInfoList[matchIndex]["id"],courseid)
                    markAttendance(studentInfoList[matchIndex]["id"],courseid)
                
            cv2.imshow("Frame", frame)
            k = cv2.waitKey(1)
            if k == ord('q'):
                break
        video.release()
        cv2.destroyAllWindows()
        return redirect('report')