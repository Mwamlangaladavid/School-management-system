from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.contrib import messages
from django.core.files.storage import FileSystemStorage #To upload Profile Picture
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.core import serializers
import json

from student_management_app.models import CustomUser, Staffs, Grades, Streams, Students, Parents, AcademicYear, FeedBackStudent, FeedBackStaffs, LeaveReportStudent, LeaveReportStaff, Attendance, AttendanceReport
from .forms import AddStudentForm, EditStudentForm
import datetime



def admin_home(request):
    all_student_count = Students.objects.all().count()
    stream_count = Streams.objects.all().count()
    grade_count = Grades.objects.all().count()
    staff_count = Staffs.objects.all().count()

    # Total streams and students in Each grade
    grade_all = Grades.objects.all()
    grade_name_list = []
    stream_count_list = []
    student_count_list_in_grade = []

    for grade in grade_all:
        streams = Streams.objects.filter(grade_id=grade.id).count()
        students = Students.objects.filter(grade_id=grade.id).count()
        grade_name_list.append(grade.grade_name)
        stream_count_list.append(streams)
        student_count_list_in_grade.append(students)
    
    stream_all = Streams.objects.all()
    stream_list = []
    student_count_list_in_stream = []
    for stream in stream_all:
        grade = Grades.objects.get(id=stream.grade_id.id)
        student_count = Students.objects.filter(grade_id=grade.id).count()
        stream_list.append(stream.stream_name)
        student_count_list_in_stream.append(student_count)
    
    # For Staffs
    staff_attendance_present_list=[]
    staff_attendance_leave_list=[]
    staff_name_list=[]

    staffs = Staffs.objects.all()
    for staff in staffs:
        stream_ids = Streams.objects.filter(staff_id=staff.admin.id)
        attendance = Attendance.objects.filter(stream_id__in=stream_ids).count()
        leaves = LeaveReportStaff.objects.filter(staff_id=staff.id, leave_status=1).count()
        staff_attendance_present_list.append(attendance)
        staff_attendance_leave_list.append(leaves)
        staff_name_list.append(staff.admin.first_name)

    # For Students
    student_attendance_present_list=[]
    student_attendance_leave_list=[]
    student_name_list=[]

    students = Students.objects.all()
    for student in students:
        attendance = AttendanceReport.objects.filter(student_id=student.id, status=True).count()
        absent = AttendanceReport.objects.filter(student_id=student.id, status=False).count()
        leaves = LeaveReportStudent.objects.filter(student_id=student.id, leave_status=1).count()
        student_attendance_present_list.append(attendance)
        student_attendance_leave_list.append(leaves+absent)
        student_name_list.append(student.first_name)


    context={
        "all_student_count": all_student_count,
        "stream_count": stream_count,
        "grade_count": grade_count,
        "staff_count": staff_count,
        "grade_name_list": grade_name_list,
        "stream_count_list": stream_count_list,
        "student_count_list_in_grade": student_count_list_in_grade,
        "stream_list": stream_list,
        "student_count_list_in_stream": student_count_list_in_stream,
        "staff_attendance_present_list": staff_attendance_present_list,
        "staff_attendance_leave_list": staff_attendance_leave_list,
        "staff_name_list": staff_name_list,
        "student_attendance_present_list": student_attendance_present_list,
        "student_attendance_leave_list": student_attendance_leave_list,
        "student_name_list": student_name_list,
    }
    return render(request, "hod_template/home_content.html", context)


def add_staff(request):
    return render(request, "hod_template/add_staff_template.html")


def add_staff_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method ")
        return redirect('add_staff')
    else:
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        address = request.POST.get('address')

        try:
            user = CustomUser.objects.create_user(username=username, password=password, email=email, first_name=first_name, last_name=last_name, user_type=2)
            user.staffs.address = address
            user.save()
            messages.success(request, "Staff Added Successfully!")
            return redirect('add_staff')
        except:
            messages.error(request, "Failed to Add Staff!")
            return redirect('add_staff')



def manage_staff(request):
    staffs = Staffs.objects.all()
    context = {
        "staffs": staffs
    }
    return render(request, "hod_template/manage_staff_template.html", context)


def edit_staff(request, staff_id):
    staff = Staffs.objects.get(admin=staff_id)

    context = {
        "staff": staff,
        "id": staff_id
    }
    return render(request, "hod_template/edit_staff_template.html", context)


def edit_staff_save(request):
    if request.method != "POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        staff_id = request.POST.get('staff_id')
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        address = request.POST.get('address')

        try:
            # INSERTING into Customuser Model
            user = CustomUser.objects.get(id=staff_id)
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.username = username
            user.save()
            
            # INSERTING into Staff Model
            staff_model = Staffs.objects.get(admin=staff_id)
            staff_model.address = address
            staff_model.save()

            messages.success(request, "Staff Updated Successfully.")
            return redirect('/edit_staff/'+staff_id)

        except:
            messages.error(request, "Failed to Update Staff.")
            return redirect('/edit_staff/'+staff_id)



def delete_staff(request, staff_id):
    staff = Staffs.objects.get(admin=staff_id)
    try:
        staff.delete()
        messages.success(request, "Staff Deleted Successfully.")
        return redirect('manage_staff')
    except:
        messages.error(request, "Failed to Delete Staff.")
        return redirect('manage_staff')




def add_grade(request):
    return render(request, "hod_template/add_grade_template.html")


def add_grade_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method!")
        return redirect('add_grade')
    else:
        grade = request.POST.get('grade')
        try:
            grade_model = Grades(grade_name=grade)
            grade_model.save()
            messages.success(request, "grade Added Successfully!")
            return redirect('add_grade')
        except:
            messages.error(request, "Failed to Add grade!")
            return redirect('add_grade')


def manage_grade(request):
    grades = Grades.objects.all()
    context = {
        "grades": grades
    }
    return render(request, "hod_template/manage_grade_template.html", context)



def edit_grade(request, grade_id):
    grade = Grades.objects.get(id=grade_id)
    context = {
        "grade": grade,
        "id": grade_id
    }
    return render(request, 'hod_template/edit_grade_template.html', context)


def edit_grade_save(request):
    if request.method != "POST":
        HttpResponse("Invalid Method")
    else:
        grade_id = request.POST.get('grade_id')
        grade_name = request.POST.get('grade')

        try:
            grade = Grades.objects.get(id=grade_id)
            grade.grade_name = grade_name
            grade.save()

            messages.success(request, "grade Updated Successfully.")
            return redirect('/edit_grade/'+grade_id)

        except:
            messages.error(request, "Failed to Update grade.")
            return redirect('/edit_grade/'+grade_id)


def delete_grade(request, grade_id):
    grade = Grades.objects.get(id=grade_id)
    try:
        grade.delete()
        messages.success(request, "grade Deleted Successfully.")
        return redirect('manage_grade')
    except:
        messages.error(request, "Failed to Delete grade.")
        return redirect('manage_grade')


def manage_academic_year(request):
    academic_years = AcademicYear.objects.all()
    context = {
        "academic_years": academic_years
    }
    return render(request, "hod_template/manage_academic_year_template.html", context)


def add_academic_year(request):
    return render(request, "hod_template/add_academic_year_template.html")


def add_academic_year_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method")
        return redirect('add_grade')
    else:
        academic_start_year = request.POST.get('academic_start_year')
        academic_end_year = request.POST.get('academic_end_year')

        try:
            academicyear = AcademicYear(academic_start_year=academic_start_year, academic_end_year=academic_end_year)
            academicyear.save()
            messages.success(request, "Academic Year added Successfully!")
            return redirect("add_academic_year")
        except:
            messages.error(request, "Failed to Add Academic Year")
            return redirect("add_academic_year")


def edit_academic_year(request, academic_id):
    academic_year = AcademicYear.objects.get(id=academic_id)
    context = {
        "academic_year": academic_year
    }
    return render(request, "hod_template/edit_academic_year_template.html", context)


def edit_academic_year_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method!")
        return redirect('manage_academic_year')
    else:
        academic_id = request.POST.get('academic_id')
        academic_start_year = request.POST.get('academic_start_year')
        academic_end_year = request.POST.get('academic_end_year')

        try:
            academic_year = AcademicYear.objects.get(id=academic_id)
            academic_year.academic_start_year = academic_start_year
            academic_year.academic_end_year = academic_end_year
            academic_year.save()

            messages.success(request, "Academic Year Updated Successfully.")
            return redirect('/edit_academic_year/'+academic_id)
        except:
            messages.error(request, "Failed to Update Academic Year.")
            return redirect('/edit_academic_year/'+academic_id)


def delete_academic_year(request, academic_id):
    academic = AcademicYear.objects.get(id=academic_id)
    try:
        academic.delete()
        messages.success(request, "Academic Deleted Successfully.")
        return redirect('manage_academic_year')
    except:
        messages.error(request, "Failed to Delete Academic.")
        return redirect('manage_academic_year')


def add_student(request):
    grades = Grades.objects.all()
    streams = Streams.objects.all()
    academic_years = AcademicYear.objects.all().order_by('academic_start_year')
 # Get all academic years ordered by name
    
    context = {
        "grades": grades,
        "streams": streams,
        "academic_years": academic_years
    }
    return render(request, 'hod_template/add_student_template.html', context)




def add_student_save(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method")
        return redirect('add_student')
    else:
        first_name = request.POST.get('first_name')
        middle_name = request.POST.get('middle_name')
        last_name = request.POST.get('last_name')
        gender = request.POST.get('gender')
        date_of_birth = request.POST.get('date_of_birth')
        address = request.POST.get('address')
        nationality = request.POST.get('nationality')
        religion = request.POST.get('religion')
        disability = request.POST.get('disability')
        grade_id = request.POST.get('grade_id')
        stream_id = request.POST.get('stream_id')
        academic_year_id = request.POST.get('academic_year_id')

        try:
            grade = Grades.objects.get(id=grade_id)
            stream = Streams.objects.get(id=stream_id)
            academic_year = AcademicYear.objects.get(id=academic_year_id)
            
            student = Students(
                first_name=first_name,
                middle_name=middle_name,
                last_name=last_name,
                gender=gender,
                date_of_birth=date_of_birth,
                address=address,
                nationality=nationality,
                religion=religion,
                disability=disability,
                grade_id=grade,
                stream_id=stream,
                academic_year_id=academic_year
            )
            student.save()
            messages.success(request, "Student Added Successfully!")
            return redirect('add_student')
        except Exception as e:
            messages.error(request, f"Failed to Add Student: {str(e)}")


def manage_student(request):
    students = Students.objects.all()
    context = {
        "students": students
    }
    return render(request, 'hod_template/manage_student_template.html', context)


def edit_student(request, student_id):
    student = Students.objects.get(id=student_id)
    academic_years = AcademicYear.objects.all()
    grades = Grades.objects.all()
    streams = Streams.objects.all()

    form = EditStudentForm(initial={
        'student_id': student.id,
        'first_name': student.first_name,
        'middle_name': student.middle_name,
        'last_name': student.last_name,
        'gender': student.gender,
        'date_of_birth': student.date_of_birth,
        'residential_address': student.residenditial_address,
        'nationality': student.nationality,
        'religion': student.religion,
        'disability': student.disability,
        'grade_id': student.grade_id,
        'stream_id': student.stream_id,
        'academic_year_id': student.academic_year_id
    })

    context = {
        'form': form,
        'student': student,
        'academic_years': academic_years,
        'grades': grades,
        'streams': streams
    }

    return render(request, 'hod_template/edit_student_template.html', context)

def edit_student_save(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("manage_student"))
        
    student_id = request.POST.get("student_id")
    first_name = request.POST.get("first_name")
    middle_name = request.POST.get("middle_name")
    last_name = request.POST.get("last_name")
    gender = request.POST.get("gender")
    date_of_birth = request.POST.get("date_of_birth")
    residential_address = request.POST.get("residential_address")
    nationality = request.POST.get("nationality")
    religion = request.POST.get("religion")
    disability = request.POST.get("disability")
    grade_id = request.POST.get("grade_id")
    stream_id = request.POST.get("stream_id")
    academic_year_id = request.POST.get("academic_year_id")

    try:
        student = Students.objects.get(id=student_id)
        student.first_name = first_name
        student.middle_name = middle_name
        student.last_name = last_name
        student.gender = gender
        student.date_of_birth = date_of_birth
        student.residenditial_address = residential_address
        student.nationality = nationality
        student.religion = religion
        student.disability = disability
        student.grade_id = Grades.objects.get(id=grade_id)
        student.stream_id = Streams.objects.get(id=stream_id)
        student.academic_year_id = AcademicYear.objects.get(id=academic_year_id)

        if request.FILES.get('student_image', False):
            student.profile_pic = request.FILES['student_image']
            
        student.save()
        messages.success(request, "Student updated successfully!")
        return HttpResponseRedirect(reverse("manage_student"))

    except Exception as e:
        messages.error(request, f"Failed to update student: {str(e)}")
        return HttpResponseRedirect(reverse("edit_student", kwargs={"student_id":student_id}))

def delete_student(request, student_id):
    student = Students.objects.get(admin=student_id)
    try:
        student.delete()
        messages.success(request, "Student Deleted Successfully.")
        return redirect('manage_student')
    except:
        messages.error(request, "Failed to Delete Student.")
        return redirect('manage_student')

def add_parent(request):
    students = Students.objects.all()
    return render(request, "hod_template/add_parent_template.html", {"students": students})

def add_parent_save(request):
    if request.method == "POST":
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        address = request.POST.get('address')
        student_id = request.POST.get('student')  # Get student ID from form
        
        # Create the CustomUser
        user = CustomUser.objects.create_user(
            username=username, 
            password=password, 
            email=email, 
            first_name=first_name, 
            last_name=last_name, 
            user_type=4  # Parent user type
        )
        
        # Get the student instance using the ID from form
        student = Students.objects.get(id=student_id)
        
        # Create parent with all required fields
        Parents.objects.create(
            admin=user,
            student=student,  # Set the student relationship
            address=address
        )

        messages.success(request, "Successfully Added Parent")
        return redirect('add_parent')


def manage_parent(request):
    parents = Parents.objects.all()
    return render(request, "hod_template/manage_parent_template.html", {"parents": parents})

def edit_parent(request, parent_id):
    parent = Parents.objects.get(id=parent_id)
    students = Students.objects.all()
    return render(request, "hod_template/edit_parent_template.html", {"parent": parent, "students": students})

def edit_parent_save(request):
    if request.method != "POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        parent_id = request.POST.get('parent_id')
        student_id = request.POST.get('student')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        username = request.POST.get('username')

        try:
            user = CustomUser.objects.get(id=parent_id)
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.username = username
            user.save()

            parent = Parents.objects.get(admin=parent_id)
            student = Students.objects.get(id=student_id)
            parent.student = student
            parent.save()

            messages.success(request, "Successfully Edited Parent")
            return redirect('/edit_parent/'+parent_id)
        except:
            messages.error(request, "Failed to Edit Parent")
            return redirect('/edit_parent/'+parent_id)

def delete_parent(request, parent_id):
    parent = Parents.objects.get(admin=parent_id)
    try:
        parent.delete()
        messages.success(request, "Parent Deleted Successfully.")
        return redirect('manage_parent')
    except:
        messages.error(request, "Failed to Delete Parent.")
        return redirect('manage_parent')



def add_stream(request):
    grades = Grades.objects.all()
    staffs = CustomUser.objects.filter(user_type=2)  # Filter for staff users
    
    context = {
        "grades": grades,
        "staffs": staffs
    }
    return render(request, 'hod_template/add_stream_template.html', context)




def add_stream_save(request):
    if request.method != "POST":
        messages.error(request, "Method Not Allowed!")
        return redirect('add_stream')
    else:
        stream_name = request.POST.get('stream')

        grade_id = request.POST.get('grade')
        grade = Grades.objects.get(id=grade_id)
        
        staff_id = request.POST.get('staff')
        staff = CustomUser.objects.get(id=staff_id)

        try:
            stream = Streams(stream_name=stream_name, grade_id=grade, staff_id=staff)
            stream.save()
            messages.success(request, "Stream Added Successfully!")
            return redirect('add_stream')
        except:
            messages.error(request, "Failed to Add Stream!")
            return redirect('add_stream')




def manage_stream(request):
    streams = Streams.objects.all()
    context = {
        "streams": streams
    }
    return render(request, 'hod_template/manage_stream_template.html', context)


def edit_stream(request, stream_id):
    stream = Streams.objects.get(id=stream_id)
    grades = Grades.objects.all()
    staffs = CustomUser.objects.filter(user_type='2')
    context = {
        "stream": stream,
        "Grades": Grades,
        "staffs": staffs,
        "id": stream_id
    }
    return render(request, 'hod_template/edit_stream_template.html', context)


def edit_stream_save(request):
    if request.method != "POST":
        HttpResponse("Invalid Method.")
    else:
        stream_id = request.POST.get('stream_id')
        stream_name = request.POST.get('stream')
        grade_id = request.POST.get('grade')
        staff_id = request.POST.get('staff')

        try:
            stream = Streams.objects.get(id=stream_id)
            stream.stream_name = stream_name

            grade = Grades.objects.get(id=grade_id)
            stream.grade_id = grade

            staff = CustomUser.objects.get(id=staff_id)
            stream.staff_id = staff
            
            stream.save()

            messages.success(request, "stream Updated Successfully.")
            # return redirect('/edit_stream/'+stream_id)
            return HttpResponseRedirect(reverse("edit_stream", kwargs={"stream_id":stream_id}))

        except:
            messages.error(request, "Failed to Update stream.")
            return HttpResponseRedirect(reverse("edit_stream", kwargs={"stream_id":stream_id}))
            # return redirect('/edit_stream/'+stream_id)



def delete_stream(request, stream_id):
    stream = Streams.objects.get(id=stream_id)
    try:
        stream.delete()
        messages.success(request, "stream Deleted Successfully.")
        return redirect('manage_stream')
    except:
        messages.error(request, "Failed to Delete stream.")
        return redirect('manage_stream')


@csrf_exempt
def check_email_exist(request):
    email = request.POST.get("email")
    user_obj = CustomUser.objects.filter(email=email).exists()
    if user_obj:
        return HttpResponse(True)
    else:
        return HttpResponse(False)


@csrf_exempt
def check_username_exist(request):
    username = request.POST.get("username")
    user_obj = CustomUser.objects.filter(username=username).exists()
    if user_obj:
        return HttpResponse(True)
    else:
        return HttpResponse(False)



def student_feedback_message(request):
    feedbacks = FeedBackStudent.objects.all()
    context = {
        "feedbacks": feedbacks
    }
    return render(request, 'hod_template/student_feedback_template.html', context)


@csrf_exempt
def student_feedback_message_reply(request):
    feedback_id = request.POST.get('id')
    feedback_reply = request.POST.get('reply')

    try:
        feedback = FeedBackStudent.objects.get(id=feedback_id)
        feedback.feedback_reply = feedback_reply
        feedback.save()
        return HttpResponse("True")

    except:
        return HttpResponse("False")


def staff_feedback_message(request):
    feedbacks = FeedBackStaffs.objects.all()
    context = {
        "feedbacks": feedbacks
    }
    return render(request, 'hod_template/staff_feedback_template.html', context)


@csrf_exempt
def staff_feedback_message_reply(request):
    feedback_id = request.POST.get('id')
    feedback_reply = request.POST.get('reply')

    try:
        feedback = FeedBackStaffs.objects.get(id=feedback_id)
        feedback.feedback_reply = feedback_reply
        feedback.save()
        return HttpResponse("True")

    except:
        return HttpResponse("False")


def student_leave_view(request):
    leaves = LeaveReportStudent.objects.all()
    context = {
        "leaves": leaves
    }
    return render(request, 'hod_template/student_leave_view.html', context)

def student_leave_approve(request, leave_id):
    leave = LeaveReportStudent.objects.get(id=leave_id)
    leave.leave_status = 1
    leave.save()
    return redirect('student_leave_view')


def student_leave_reject(request, leave_id):
    leave = LeaveReportStudent.objects.get(id=leave_id)
    leave.leave_status = 2
    leave.save()
    return redirect('student_leave_view')


def staff_leave_view(request):
    leaves = LeaveReportStaff.objects.all()
    context = {
        "leaves": leaves
    }
    return render(request, 'hod_template/staff_leave_view.html', context)


def staff_leave_approve(request, leave_id):
    leave = LeaveReportStaff.objects.get(id=leave_id)
    leave.leave_status = 1
    leave.save()
    return redirect('staff_leave_view')


def staff_leave_reject(request, leave_id):
    leave = LeaveReportStaff.objects.get(id=leave_id)
    leave.leave_status = 2
    leave.save()
    return redirect('staff_leave_view')


def admin_view_attendance(request):
    streams = Streams.objects.all()
    academic_years = AcademicYear.objects.all()
    context = {
        "streams": streams,
        "academic_years": academic_years
    }
    return render(request, "hod_template/admin_view_attendance.html", context)


@csrf_exempt
def admin_get_attendance_dates(request):
    # Getting Values from Ajax POST 'Fetch Student'
    stream_id = request.POST.get("stream")
    academic_year = request.POST.get("academic_year_id")

    # Students enroll to grade, grade has streams
    # Getting all data from stream model based on stream_id
    stream_model = Streams.objects.get(id=stream_id)

    academic_year_model = AcademicYear.objects.get(id=academic_year)

    # students = Students.objects.filter(grade_id=stream_model.grade_id, academic_year_id=academic_year_model)
    attendance = Attendance.objects.filter(stream_id=stream_model, academic_year_id=academic_year_model)

    # Only Passing Student Id and Student Name Only
    list_data = []

    for attendance_single in attendance:
        data_small={"id":attendance_single.id, "attendance_date":str(attendance_single.attendance_date), "academic_year_id":attendance_single.academic_year_id.id}
        list_data.append(data_small)

    return JsonResponse(json.dumps(list_data), content_type="application/json", safe=False)


@csrf_exempt
def admin_get_attendance_student(request):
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


def admin_profile(request):
    user = CustomUser.objects.get(id=request.user.id)

    context={
        "user": user
    }
    return render(request, 'hod_template/admin_profile.html', context)


def admin_profile_update(request):
    if request.method != "POST":
        messages.error(request, "Invalid Method!")
        return redirect('admin_profile')
    else:
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')

        try:
            customuser = CustomUser.objects.get(id=request.user.id)
            customuser.first_name = first_name
            customuser.last_name = last_name
            if password != None and password != "":
                customuser.set_password(password)
            customuser.save()
            messages.success(request, "Profile Updated Successfully")
            return redirect('admin_profile')
        except:
            messages.error(request, "Failed to Update Profile")
            return redirect('admin_profile')
    


def staff_profile(request):
    pass


def student_profile(requtest):
    pass
