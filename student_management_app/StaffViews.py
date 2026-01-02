from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.contrib import messages
from django.core.files.storage import FileSystemStorage #To upload Profile Picture
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.core import serializers
import json


from student_management_app.models import CustomUser, Staffs, Grades, Streams, Students, AcademicYear, Attendance, AttendanceReport, LeaveReportStaff, FeedBackStaffs, StudentResult

import face_recognition
import numpy as np
import cv2
from .models import FaceEncoding

@csrf_exempt
def staff_take_attendance_with_face(request):
    if request.method == 'POST':
        stream_id = request.POST.get('stream_id')
        academic_year_id = request.POST.get('academic_year_id')
        
        stream = Streams.objects.get(id=stream_id)
        academic_year = AcademicYear.objects.get(id=academic_year_id)
        
        # Get students and their face encodings
        students = Students.objects.filter(
            grade_id=stream.grade_id,
            academic_year_id=academic_year
        )
        
        known_face_encodings = []
        known_students = []
        
        for student in students:
            face_encoding = FaceEncoding.objects.filter(student=student).first()
            if face_encoding:
                known_face_encodings.append(np.frombuffer(face_encoding.face_encoding))
                known_students.append(student)

        video_capture = cv2.VideoCapture(0)
        attendance_marked = set()

        while True:
            ret, frame = video_capture.read()
            if not ret:
                continue
                
            # Convert BGR to RGB and ensure 8-bit format
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            rgb_small_frame = rgb_small_frame.astype(np.uint8)  # Ensure 8-bit format


            
            # Process faces
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

            # Scale back face locations
            face_locations = [(top*4, right*4, bottom*4, left*4) 
                            for (top, right, bottom, left) in face_locations]

            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
                
                if True in matches:
                    match_index = matches.index(True)
                    student = known_students[match_index]
                    
                    if student.id not in attendance_marked:
                        # Mark attendance
                        attendance = Attendance.objects.create(
                            stream_id=stream,
                            attendance_date=datetime.now().date(),
                            academic_year_id=academic_year
                        )
                        
                        AttendanceReport.objects.create(
                            student_id=student,
                            attendance_id=attendance,
                            status=True
                        )
                        
                        attendance_marked.add(student.id)
                        
                        # Visual feedback
                        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                        cv2.putText(frame, student.first_name, (left, top - 10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)

            cv2.imshow('Attendance System', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        video_capture.release()
        cv2.destroyAllWindows()
        
        messages.success(request, "Attendance marked successfully")
        return redirect('staff_take_attendance')

    streams = Streams.objects.filter(staff_id=request.user.id)
    academic_years = AcademicYear.objects.all()
    context = {
        "streams": streams,
        "academic_years": academic_years
    }
    return render(request, "staff_template/take_attendance_face_template.html", context)


def add_student_face_encoding(request):
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        face_image = request.FILES['face_image']
        
        fs = FileSystemStorage()
        filename = fs.save(f'face_images/{face_image.name}', face_image)
        image_path = fs.path(filename)
        
        image = face_recognition.load_image_file(image_path)
        face_encoding = face_recognition.face_encodings(image)[0]
        
        FaceEncoding.objects.create(
            student_id=student_id,
            face_encoding=face_encoding.tobytes()
        )
        
        fs.delete(filename)
        messages.success(request, "Face encoding added successfully")
        return redirect('manage_student')

def staff_home(request):
    # Fetching All Students under Staff
    streams = Streams.objects.filter(staff_id=request.user.id)
    grade_id_list = []
    for stream in streams:
        grade = Grades.objects.get(id=stream.grade_id.id)
        grade_id_list.append(grade.id)
    
    final_grade = []
    # Removing Duplicate grade Id
    for grade_id in grade_id_list:
        if grade_id not in final_grade:
            final_grade.append(grade_id)
    
    students_count = Students.objects.filter(grade_id__in=final_grade).count()
    stream_count = streams.count()

    # Fetch All Attendance Count
    attendance_count = Attendance.objects.filter(stream_id__in=streams).count()

    # Fetch All Approve Leave
    staff = Staffs.objects.get(admin=request.user.id)
    leave_count = LeaveReportStaff.objects.filter(staff_id=staff.id, leave_status=1).count()

    #Fetch Attendance Data by Streams
    stream_list = []
    attendance_list = []
    for stream in streams:
        attendance_count1 = Attendance.objects.filter(stream_id=stream.id).count()
        stream_list.append(stream.stream_name)
        attendance_list.append(attendance_count1)


    students_attendance = Students.objects.filter(grade_id__in=final_grade)
    student_list = []
    student_list_attendance_present = []
    student_list_attendance_absent = []
    for student in students_attendance:
        attendance_present_count = AttendanceReport.objects.filter(status=True, student_id=student.id).count()
        attendance_absent_count = AttendanceReport.objects.filter(status=False, student_id=student.id).count()
        student_list.append(student.first_name+" "+ student.last_name)
        student_list_attendance_present.append(attendance_present_count)
        student_list_attendance_absent.append(attendance_absent_count)

    context={
        "students_count": students_count,
        "attendance_count": attendance_count,
        "leave_count": leave_count,
        "stream_count": stream_count,
        "stream_list": stream_list,
        "attendance_list": attendance_list,
        "student_list": student_list,
        "attendance_present_list": student_list_attendance_present,
        "attendance_absent_list": student_list_attendance_absent
    }
    return render(request, "staff_template/staff_home_template.html", context)



def staff_take_attendance(request):
    streams = Streams.objects.filter(staff_id=request.user.id)
    academic_years = AcademicYear.objects.all()
    context = {
        "streams": streams,
        "academic_years": academic_years
    }
    return render(request, "staff_template/take_attendance_template.html", context)


def staff_apply_leave(request):
    staff_obj = Staffs.objects.get(admin=request.user.id)
    leave_data = LeaveReportStaff.objects.filter(staff_id=staff_obj)
    context = {
        "leave_data": leave_data
    }
    return render(request, "staff_template/staff_apply_leave_template.html", context)


def staff_apply_leave_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method")
        return redirect('staff_apply_leave')
    else:
        leave_date = request.POST.get('leave_date')
        leave_message = request.POST.get('leave_message')

        staff_obj = Staffs.objects.get(admin=request.user.id)
        try:
            leave_report = LeaveReportStaff(staff_id=staff_obj, leave_date=leave_date, leave_message=leave_message, leave_status=0)
            leave_report.save()
            messages.success(request, "Applied for Leave.")
            return redirect('staff_apply_leave')
        except:
            messages.error(request, "Failed to Apply Leave")
            return redirect('staff_apply_leave')


def staff_feedback(request):
    staff_obj = Staffs.objects.get(admin=request.user.id)
    feedback_data = FeedBackStaffs.objects.filter(staff_id=staff_obj)
    context = {
        "feedback_data":feedback_data
    }
    return render(request, "staff_template/staff_feedback_template.html", context)


def staff_feedback_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method.")
        return redirect('staff_feedback')
    else:
        feedback = request.POST.get('feedback_message')
        staff_obj = Staffs.objects.get(admin=request.user.id)

        try:
            add_feedback = FeedBackStaffs(staff_id=staff_obj, feedback=feedback, feedback_reply="")
            add_feedback.save()
            messages.success(request, "Feedback Sent.")
            return redirect('staff_feedback')
        except:
            messages.error(request, "Failed to Send Feedback.")
            return redirect('staff_feedback')


# WE don't need csrf_token when using Ajax
@csrf_exempt
def get_students(request):
    # Getting Values from Ajax POST 'Fetch Student'
    stream_id = request.POST.get("stream")
    academic_year = request.POST.get("academic_year")

    # Students enroll to grade, grade has Streams
    # Getting all data from stream model based on stream_id
    stream_model = Streams.objects.get(id=stream_id)

    academic_model = AcademicYear.objects.get(id=academic_year)

    students = Students.objects.filter(grade_id=stream_model.grade_id, academic_year_id=academic_model)

    # Only Passing Student Id and Student Name Only
    list_data = []

    for student in students:
        data_small={"id":student.id, "name":student.first_name+" "+student.last_name}
        list_data.append(data_small)

    return JsonResponse(json.dumps(list_data), content_type="application/json", safe=False)




@csrf_exempt
def save_attendance_data(request):
    # Get Values from Staff Take Attendance form via AJAX
    student_ids = request.POST.get("student_ids")
    stream_id = request.POST.get("stream_id")
    attendance_date = request.POST.get("attendance_date")
    academic_year_id = request.POST.get("academic_year_id")

    stream_model = Streams.objects.get(id=stream_id)
    academic_year_model = AcademicYear.objects.get(id=academic_year_id)

    json_student = json.loads(student_ids)

    try:
        # First save Attendance record
        attendance = Attendance(
            stream_id=stream_model, 
            attendance_date=attendance_date,
            academic_year_id=academic_year_model
        )
        attendance.save()

        # Then save individual student attendance reports
        for stud in json_student:
            student = Students.objects.get(admin=stud['id'])
            attendance_report = AttendanceReport(
                student_id=student,
                attendance_id=attendance,
                status=stud['status']
            )
            attendance_report.save()
        return HttpResponse("OK")
    except Exception as e:
        print(e) # For debugging
        return HttpResponse("Error")




def staff_update_attendance(request):
    streams = Streams.objects.filter(staff_id=request.user.id)
    academic_years = AcademicYear.objects.all()
    context = {
        "streams": streams,
        "academic_years": academic_years
    }
    return render(request, "staff_template/update_attendance_template.html", context)

@csrf_exempt
def get_attendance_dates(request):
    

    # Getting Values from Ajax POST 'Fetch Student'
    stream_id = request.POST.get("stream")
    academic_year = request.POST.get("academic_year_id")

    # Students enroll to grade, grade has Streams
    # Getting all data from stream model based on stream_id
    stream_model = Streams.objects.get(id=stream_id)

    academic_model = AcademicYear.objects.get(id=academic_year)

    # students = Students.objects.filter(grade_id=stream_model.grade_id, academic_year_id=academic_model)
    attendance = Attendance.objects.filter(stream_id=stream_model, academic_year_id=academic_model)

    # Only Passing Student Id and Student Name Only
    list_data = []

    for attendance_single in attendance:
        data_small={"id":attendance_single.id, "attendance_date":str(attendance_single.attendance_date), "academic_year_id":attendance_single.academic_year_id.id}
        list_data.append(data_small)

    return JsonResponse(json.dumps(list_data), content_type="application/json", safe=False)


@csrf_exempt
def get_attendance_student(request):
    # Getting Values from Ajax POST 'Fetch Student'
    attendance_date = request.POST.get('attendance_date')
    attendance = Attendance.objects.get(id=attendance_date)

    attendance_data = AttendanceReport.objects.filter(attendance_id=attendance)
    # Only Passing Student Id and Student Name Only
    list_data = []

    for student in attendance_data:
        data_small={"id":student.student_id.admin.id, "name":student.student_id.admin.first_name+" "+student.student_id.admin.last_name, "status":student.status}
        list_data.append(data_small)

    return JsonResponse(json.dumps(list_data), content_type="application/json", safe=False)


@csrf_exempt
def update_attendance_data(request):
    student_ids = request.POST.get("student_ids")

    attendance_date = request.POST.get("attendance_date")
    attendance = Attendance.objects.get(id=attendance_date)

    json_student = json.loads(student_ids)

    try:
        
        for stud in json_student:
            # Attendance of Individual Student saved on AttendanceReport Model
            student = Students.objects.get(admin=stud['id'])

            attendance_report = AttendanceReport.objects.get(student_id=student, attendance_id=attendance)
            attendance_report.status=stud['status']

            attendance_report.save()
        return HttpResponse("OK")
    except:
        return HttpResponse("Error")


def staff_profile(request):
    user = CustomUser.objects.get(id=request.user.id)
    staff = Staffs.objects.get(admin=user)

    context={
        "user": user,
        "staff": staff
    }
    return render(request, 'staff_template/staff_profile.html', context)


def staff_profile_update(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method!")
        return redirect('staff_profile')
    else:
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        address = request.POST.get('address')

        try:
            customuser = CustomUser.objects.get(id=request.user.id)
            customuser.first_name = first_name
            customuser.last_name = last_name
            if password != None and password != "":
                customuser.set_password(password)
            customuser.save()

            staff = Staffs.objects.get(admin=customuser.id)
            staff.address = address
            staff.save()

            messages.success(request, "Profile Updated Successfully")
            return redirect('staff_profile')
        except:
            messages.error(request, "Failed to Update Profile")
            return redirect('staff_profile')



def staff_add_result(request):
    streams = Streams.objects.filter(staff_id=request.user.id)
    academic_years = AcademicYear.objects.all()
    context = {
        "streams": streams,
        "academic_years": academic_years,
    }
    return render(request, "staff_template/add_result_template.html", context)


def staff_add_result_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method")
        return redirect('staff_add_result')
    else:
        student_admin_id = request.POST.get('student_list')
        assignment_marks = request.POST.get('assignment_marks')
        exam_marks = request.POST.get('exam_marks')
        stream_id = request.POST.get('stream')

        student_obj = Students.objects.get(admin=student_admin_id)
        stream_obj = Streams.objects.get(id=stream_id)

        try:
            # Check if Students Result Already Exists or not
            check_exist = StudentResult.objects.filter(stream_id=stream_obj, student_id=student_obj).exists()
            if check_exist:
                result = StudentResult.objects.get(stream_id=stream_obj, student_id=student_obj)
                result.stream_assignment_marks = assignment_marks
                result.stream_exam_marks = exam_marks
                result.save()
                messages.success(request, "Result Updated Successfully!")
                return redirect('staff_add_result')
            else:
                result = StudentResult(student_id=student_obj, stream_id=stream_obj, stream_exam_marks=exam_marks, stream_assignment_marks=assignment_marks)
                result.save()
                messages.success(request, "Result Added Successfully!")
                return redirect('staff_add_result')
        except:
            messages.error(request, "Failed to Add Result!")
            return redirect('staff_add_result')
