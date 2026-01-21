from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, Subject, Mark


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'user_type', 'password']
        read_only_fields = ['id']
    
    def create(self, validated_data):
        """Create user with encrypted password"""
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)  # This encrypts the password!
        user.save()
        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    username = serializers.CharField()
    password = serializers.CharField(style={'input_type': 'password'})
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('Invalid credentials')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled')
            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError('Must include "username" and "password"')


class SubjectSerializer(serializers.ModelSerializer):
    """Serializer for Subject model"""
    teacher_name = serializers.CharField(source='teacher.get_full_name', read_only=True)
    
    class Meta:
        model = Subject
        fields = ['id', 'name', 'code', 'description', 'max_marks', 'teacher', 'teacher_name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class MarkSerializer(serializers.ModelSerializer):
    """Serializer for Mark model"""
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    subject_code = serializers.CharField(source='subject.code', read_only=True)
    subject_max_marks = serializers.IntegerField(source='subject.max_marks', read_only=True)
    percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = Mark
        fields = [
            'id', 'student', 'student_name', 'subject', 'subject_name', 
            'subject_code', 'subject_max_marks', 'marks_obtained', 
            'percentage', 'remarks', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_percentage(self, obj):
        return round(obj.get_percentage(), 2)
    
    def validate(self, attrs):
        """Validate that marks don't exceed max marks"""
        marks_obtained = attrs.get('marks_obtained')
        subject = attrs.get('subject')
        
        if marks_obtained and subject:
            if marks_obtained > subject.max_marks:
                raise serializers.ValidationError(
                    f"Marks obtained ({marks_obtained}) cannot exceed maximum marks ({subject.max_marks})"
                )
        
        return attrs