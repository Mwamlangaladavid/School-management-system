from rest_framework.decorators import api_view
from rest_framework.response import Response
from student_management_app.EmailBackEnd import EmailBackEnd
from django.contrib.auth import login

@api_view(['POST'])
def login_view(request):
    email = request.data.get('email')
    password = request.data.get('password')
    
    user = EmailBackEnd.authenticate(request, username=email, password=password)
    
    if user is not None:
        login(request, user)
        return Response({
            'status': 'success',
            'user_type': user.user_type,
            'token': 'your-token-logic-here'
        })
    return Response({'status': 'error'}, status=401)

@api_view(['GET'])
def get_student_info(request):
    # Add your student info logic here
    return Response({'status': 'success'})
