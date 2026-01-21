from rest_framework import viewsets, status, generics
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from django.db.models import Sum
from .models import User, Subject, Mark
from .serializers import (
    UserSerializer, UserLoginSerializer, SubjectSerializer, MarkSerializer
)
from .permissions import IsTeacher, IsTeacherOrReadOnly


@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """Register a new user (student or teacher)"""
    serializer = UserSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'user': UserSerializer(user).data,
            'token': token.key,
            'message': 'User registered successfully'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    """Login user and return authentication token"""
    serializer = UserLoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data,
            'message': 'Login successful'
        }, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """Logout user by deleting authentication token"""
    try:
        request.user.auth_token.delete()
        return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    """Get current user profile"""
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


class SubjectViewSet(viewsets.ModelViewSet):
    """ViewSet for Subject CRUD operations"""
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated, IsTeacherOrReadOnly]
    
    def get_queryset(self):
        """Teachers see all subjects, students see subjects they're enrolled in"""
        user = self.request.user
        if user.user_type == 'teacher':
            return Subject.objects.all()
        else:
            return Subject.objects.filter(marks__student=user).distinct()


class MarkViewSet(viewsets.ModelViewSet):
    """ViewSet for Mark CRUD operations"""
    queryset = Mark.objects.all()
    serializer_class = MarkSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Teachers see all marks, students see only their own marks"""
        user = self.request.user
        if user.user_type == 'teacher':
            return Mark.objects.all().select_related('student', 'subject')
        else:
            return Mark.objects.filter(student=user).select_related('subject')
    
    def get_permissions(self):
        """Teachers can perform all operations, students can only read"""
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsAuthenticated, IsTeacher]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def student_report(request):
    """Get comprehensive report card for a student"""
    student_id = request.query_params.get('student_id', None)
    
    if request.user.user_type == 'student':
        student_id = request.user.id
    elif not student_id:
        return Response({
            'error': 'student_id query parameter is required for teachers'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        student = User.objects.get(id=student_id, user_type='student')
    except User.DoesNotExist:
        return Response({'error': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)
    
    marks = Mark.objects.filter(student=student).select_related('subject')
    
    if not marks.exists():
        return Response({
            'message': 'No marks found for this student',
            'student_id': student.id,
            'student_name': student.get_full_name(),
        }, status=status.HTTP_200_OK)
    
    total_marks_obtained = marks.aggregate(total=Sum('marks_obtained'))['total'] or 0
    total_max_marks = sum(mark.subject.max_marks for mark in marks)
    overall_percentage = (float(total_marks_obtained) / float(total_max_marks)) * 100 if total_max_marks > 0 else 0
    
    report_data = {
        'student_id': student.id,
        'student_name': student.get_full_name() or student.username,
        'student_username': student.username,
        'total_subjects': marks.count(),
        'total_marks_obtained': total_marks_obtained,
        'total_max_marks': total_max_marks,
        'overall_percentage': round(overall_percentage, 2),
        'marks': MarkSerializer(marks, many=True).data
    }
    
    return Response(report_data)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsTeacher])
def list_students(request):
    """List all students (teachers only)"""
    students = User.objects.filter(user_type='student')
    serializer = UserSerializer(students, many=True)
    return Response(serializer.data)