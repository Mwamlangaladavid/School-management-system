from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.core import serializers
import json

from student_management_app.models import CustomUser, Parents, Students, Streams, AcademicYear, LeaveReportStudent, StudentResult, AttendanceReport, FeedBackStudent

def parent_home(request):
    parent = Parents.objects.get(admin=request.user)
    student = parent.student
    
    total_streams = Streams.objects.filter(grade_id=student.grade_id).count()
    attendance_reports = AttendanceReport.objects.filter(student_id=student).order_by('-attendance_id__attendance_date')
    
    return render(request, "parent_template/parent_home_template.html", {
        "total_streams": total_streams,
        "attendance_reports": attendance_reports,
        "student": student
    })




def parent_apply_leave(request):
    parent = Parents.objects.get(admin=request.user)
    student = parent.student
    leave_data = LeaveReportStudent.objects.filter(student_id=student)
    return render(request, "parent_template/parent_apply_leave.html", {
        "leave_data": leave_data,
        "student": student
    })

def parent_apply_leave_save(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("parent_apply_leave"))
    
    parent = Parents.objects.get(admin=request.user)
    student = parent.student
    leave_date = request.POST.get("leave_date")
    leave_msg = request.POST.get("leave_msg")

    try:
        leave_report = LeaveReportStudent(
            student_id=student,
            leave_date=leave_date,
            leave_message=leave_msg,
            leave_status=0
        )
        leave_report.save()
        messages.success(request, "Successfully Applied for Leave")
        return HttpResponseRedirect(reverse("parent_apply_leave"))
    except:
        messages.error(request, "Failed To Apply for Leave")
        return HttpResponseRedirect(reverse("parent_apply_leave"))
def parent_feedback(request):
    parent = Parents.objects.get(admin=request.user)
    student = parent.student
    feedback_data = FeedBackStudent.objects.filter(student_id=student)
    return render(request, "parent_template/parent_feedback.html", {
        "feedback_data": feedback_data,
        "student": student
    })

def parent_feedback_save(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("parent_feedback"))
    
    parent = Parents.objects.get(admin=request.user)
    student = parent.student
    feedback_msg = request.POST.get("feedback_msg")

    try:
        feedback = FeedBackStudent(
            student_id=student,
            feedback=feedback_msg,
            feedback_reply=""
        )
        feedback.save()
        messages.success(request, "Successfully Sent Feedback")
        return HttpResponseRedirect(reverse("parent_feedback"))
    except:
        messages.error(request, "Failed To Send Feedback")
        return HttpResponseRedirect(reverse("parent_feedback"))

def parent_view_attendance(request):
    try:
        parent = Parents.objects.get(admin=request.user.id)
        student = parent.student
        streams = Streams.objects.filter(id=student.stream_id.id)
        context = {
            'streams': streams,
            'student': student
        }
        return render(request, 'parent_template/parent_view_attendance.htm', context)
    except Parents.DoesNotExist:
        messages.error(request, "Parent record not found")
        return redirect('parent_home')




@csrf_exempt
def parent_get_attendance(request):
    stream_id=request.POST.get("stream")
    start_date=request.POST.get("start_date")
    end_date=request.POST.get("end_date")
    
    stream_obj=Streams.objects.get(id=stream_id)
    student_obj=Students.objects.get(id=request.user.id)
    attendance=Attendance.objects.filter(attendance_date__range=(start_date,end_date),stream_id=stream_obj)
    attendance_reports=AttendanceReport.objects.filter(attendance_id__in=attendance,student_id=student_obj)
    
    json_data=[]
    for attendance_report in attendance_reports:
        data={"id":attendance_report.id,"attendance_date":str(attendance_report.attendance_id.attendance_date),"status":attendance_report.status}
        json_data.append(data)
    return JsonResponse(json.dumps(json_data),safe=False)

def parent_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    student=Students.objects.get(id=user)
    return render(request,"parent_template/parent_profile.html",{"user":user,"student":student})

def parent_profile_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("parent_profile"))
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        password=request.POST.get("password")
        try:
            customuser=CustomUser.objects.get(id=request.user.id)
            customuser.first_name=first_name
            customuser.last_name=last_name
            if password!=None and password!="":
                customuser.set_password(password)
            customuser.save()
            messages.success(request, "Successfully Updated Profile")
            return HttpResponseRedirect(reverse("parent_profile"))
        except:
            messages.error(request, "Failed to Update Profile")
            return HttpResponseRedirect(reverse("parent_profile"))

@csrf_exempt
def parent_fcmtoken_save(request):
    token=request.POST.get("token")
    try:
        student=Students.objects.get(id=request.user.id)
        student.fcm_token=token
        student.save()
        return HttpResponse("True")
    except:
        return HttpResponse("False")

def parent_view_result(request):
    parent = Parents.objects.get(admin=request.user)
    student = parent.student
    studentresult = StudentResult.objects.filter(student_id=student.id)
    return render(request, "parent_template/parent_result.html", {
        "studentresult": studentresult,
        "student": student
    })
