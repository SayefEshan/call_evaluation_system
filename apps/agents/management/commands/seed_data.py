"""
Seed command to populate the database with sample data.
Run with: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.agents.models import Category, Agent
from apps.criteria.models import Criterion, EvaluationForm, FormCriterion, ScoringType
from apps.calls.models import CallRecord, CallStatus
from apps.evaluations.models import Evaluation, CriterionScore, EvaluationStatus


User = get_user_model()


class Command(BaseCommand):
    help = 'Seeds the database with sample data for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before seeding',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            self._clear_data()

        self.stdout.write('Seeding database...')
        
        # Create superuser if not exists
        self._create_superuser()
        
        # Create categories
        categories = self._create_categories()
        
        # Create agents
        agents = self._create_agents(categories)
        
        # Create criteria
        criteria = self._create_criteria()
        
        # Create evaluation forms
        forms = self._create_evaluation_forms(categories, criteria)
        
        # Create sample calls
        calls = self._create_sample_calls(agents)
        
        # Create sample evaluations
        self._create_sample_evaluations(calls, forms, criteria)
        
        self.stdout.write(self.style.SUCCESS('✅ Database seeded successfully!'))

    def _clear_data(self):
        """Clear all seeded data"""
        CriterionScore.objects.all().delete()
        Evaluation.objects.all().delete()
        CallRecord.objects.all().delete()
        FormCriterion.objects.all().delete()
        EvaluationForm.objects.all().delete()
        Criterion.objects.all().delete()
        Agent.objects.all().delete()
        Category.objects.all().delete()

    def _create_superuser(self):
        """Create admin superuser"""
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='admin123'
            )
            self.stdout.write('  ✓ Created superuser: admin / admin123')
        else:
            self.stdout.write('  ✓ Superuser already exists')

    def _create_categories(self):
        """Create agent categories"""
        categories_data = [
            {'name': 'Sales', 'description': 'Sales team handling product inquiries and purchases'},
            {'name': 'Technical Support', 'description': 'Technical support for product issues'},
            {'name': 'Customer Service', 'description': 'General customer service and inquiries'},
            {'name': 'Billing', 'description': 'Billing and payment related calls'},
        ]
        
        categories = {}
        for data in categories_data:
            cat, created = Category.objects.get_or_create(
                name=data['name'],
                defaults={'description': data['description']}
            )
            categories[data['name']] = cat
            status = 'created' if created else 'exists'
            self.stdout.write(f"  ✓ Category '{data['name']}' {status}")
        
        return categories

    def _create_agents(self, categories):
        """Create sample agents"""
        agents_data = [
            {'name': 'John Smith', 'employee_id': 'EMP001', 'email': 'john.smith@example.com', 'category': 'Sales'},
            {'name': 'Sarah Johnson', 'employee_id': 'EMP002', 'email': 'sarah.j@example.com', 'category': 'Sales'},
            {'name': 'Mike Wilson', 'employee_id': 'EMP003', 'email': 'mike.w@example.com', 'category': 'Technical Support'},
            {'name': 'Emily Brown', 'employee_id': 'EMP004', 'email': 'emily.b@example.com', 'category': 'Technical Support'},
            {'name': 'David Lee', 'employee_id': 'EMP005', 'email': 'david.l@example.com', 'category': 'Customer Service'},
            {'name': 'Lisa Garcia', 'employee_id': 'EMP006', 'email': 'lisa.g@example.com', 'category': 'Billing'},
        ]
        
        agents = []
        for data in agents_data:
            agent, created = Agent.objects.get_or_create(
                employee_id=data['employee_id'],
                defaults={
                    'name': data['name'],
                    'email': data['email'],
                    'category': categories.get(data['category'])
                }
            )
            agents.append(agent)
            status = 'created' if created else 'exists'
            self.stdout.write(f"  ✓ Agent '{data['name']}' {status}")
        
        return agents

    def _create_criteria(self):
        """Create evaluation criteria"""
        criteria_data = [
            {
                'name': 'Greeting & Introduction',
                'description': 'Agent properly greets the customer, introduces themselves and the company, and asks how they can help.',
                'keywords': 'hello, hi, welcome, thank you for calling, my name is, how can I help',
                'max_score': 10
            },
            {
                'name': 'Active Listening',
                'description': 'Agent demonstrates active listening by acknowledging customer concerns, asking clarifying questions, and not interrupting.',
                'keywords': 'I understand, I see, let me clarify, could you explain, so what you are saying',
                'max_score': 10
            },
            {
                'name': 'Problem Identification',
                'description': 'Agent accurately identifies the customer\'s issue or need through appropriate questioning.',
                'keywords': 'what seems to be, can you describe, when did this start, what happened',
                'max_score': 10
            },
            {
                'name': 'Solution Quality',
                'description': 'Agent provides accurate, complete, and helpful solutions to the customer\'s problem.',
                'keywords': 'solution, resolve, fix, here is what we can do, let me help you with',
                'max_score': 10
            },
            {
                'name': 'Communication Clarity',
                'description': 'Agent communicates clearly without jargon, at an appropriate pace, and confirms customer understanding.',
                'keywords': 'does that make sense, do you understand, let me explain, in other words',
                'max_score': 10
            },
            {
                'name': 'Empathy & Professionalism',
                'description': 'Agent shows empathy, maintains professional tone, and manages difficult situations calmly.',
                'keywords': 'I apologize, I am sorry, I understand your frustration, I appreciate your patience',
                'max_score': 10
            },
            {
                'name': 'Call Closing',
                'description': 'Agent properly summarizes the call, confirms resolution, and thanks the customer.',
                'keywords': 'is there anything else, thank you for calling, have a great day, resolved, summary',
                'max_score': 10
            },
            {
                'name': 'Compliance & Protocol',
                'description': 'Agent follows required compliance scripts, disclosures, and company protocols.',
                'keywords': 'for quality purposes, this call may be recorded, privacy policy, terms and conditions',
                'max_score': 10
            },
        ]
        
        criteria = {}
        for data in criteria_data:
            criterion, created = Criterion.objects.get_or_create(
                name=data['name'],
                defaults={
                    'description': data['description'],
                    'keywords': data['keywords'],
                    'scoring_type': ScoringType.NUMERIC,
                    'max_score': data['max_score']
                }
            )
            criteria[data['name']] = criterion
            status = 'created' if created else 'exists'
            self.stdout.write(f"  ✓ Criterion '{data['name']}' {status}")
        
        return criteria

    def _create_evaluation_forms(self, categories, criteria):
        """Create evaluation forms with criteria"""
        forms_data = [
            {
                'name': 'General Call Evaluation',
                'description': 'Standard evaluation form for all call types',
                'is_default': True,
                'category': None,
                'criteria': [
                    ('Greeting & Introduction', 2),
                    ('Active Listening', 2),
                    ('Problem Identification', 2),
                    ('Solution Quality', 3),
                    ('Communication Clarity', 2),
                    ('Empathy & Professionalism', 2),
                    ('Call Closing', 1),
                ]
            },
            {
                'name': 'Sales Call Evaluation',
                'description': 'Evaluation form specifically for sales calls',
                'is_default': False,
                'category': 'Sales',
                'criteria': [
                    ('Greeting & Introduction', 2),
                    ('Active Listening', 2),
                    ('Problem Identification', 3),
                    ('Solution Quality', 3),
                    ('Communication Clarity', 2),
                    ('Empathy & Professionalism', 1),
                    ('Call Closing', 2),
                ]
            },
            {
                'name': 'Technical Support Evaluation',
                'description': 'Evaluation form for technical support calls',
                'is_default': False,
                'category': 'Technical Support',
                'criteria': [
                    ('Greeting & Introduction', 1),
                    ('Active Listening', 2),
                    ('Problem Identification', 3),
                    ('Solution Quality', 4),
                    ('Communication Clarity', 3),
                    ('Empathy & Professionalism', 2),
                    ('Call Closing', 1),
                    ('Compliance & Protocol', 2),
                ]
            },
        ]
        
        forms = {}
        for data in forms_data:
            category = categories.get(data['category']) if data['category'] else None
            form, created = EvaluationForm.objects.get_or_create(
                name=data['name'],
                defaults={
                    'description': data['description'],
                    'is_default': data['is_default'],
                    'category': category
                }
            )
            forms[data['name']] = form
            
            # Add criteria to form
            if created:
                for order, (criterion_name, weight) in enumerate(data['criteria']):
                    FormCriterion.objects.create(
                        form=form,
                        criterion=criteria[criterion_name],
                        weight=weight,
                        order=order
                    )
            
            status = 'created' if created else 'exists'
            self.stdout.write(f"  ✓ Form '{data['name']}' {status}")
        
        return forms

    def _create_sample_calls(self, agents):
        """Create sample call records"""
        calls_data = [
            {
                'agent': agents[0],  # John Smith - Sales
                'transcript': '''[00:00-00:05] Agent: Hello, thank you for calling ABC Company. My name is John. How can I help you today?
[00:05-00:12] Customer: Hi John, I'm interested in purchasing your premium subscription plan.
[00:12-00:25] Agent: That's great! I'd be happy to help you with that. Before we proceed, may I ask what features are most important to you?
[00:25-00:40] Customer: I need the analytics dashboard and team collaboration features.
[00:40-00:55] Agent: Perfect. Our premium plan includes both of those features, plus unlimited storage. The monthly cost is $49.99. Would you like me to set that up for you?
[00:55-01:10] Customer: Yes, that sounds good. Let's do it.
[01:10-01:30] Agent: Excellent! I'll need your email address to create your account. Also, I want to let you know this call may be recorded for quality purposes.
[01:30-02:00] Customer: Sure, it's customer@email.com
[02:00-02:20] Agent: Thank you. I've set up your account and you should receive a confirmation email shortly. Is there anything else I can help you with today?
[02:20-02:30] Customer: No, that's all. Thanks!
[02:30-02:40] Agent: You're welcome! Thank you for choosing ABC Company. Have a great day!''',
                'language': 'en',
                'duration_seconds': 160,
                'status': CallStatus.TRANSCRIBED
            },
            {
                'agent': agents[2],  # Mike Wilson - Tech Support
                'transcript': '''[00:00-00:05] Agent: Technical support, this is Mike. How can I assist you?
[00:05-00:20] Customer: Hi, my internet keeps disconnecting every few minutes and I've already tried restarting the router.
[00:20-00:35] Agent: I'm sorry to hear that. I understand how frustrating connection issues can be. Let me help you troubleshoot this. Can you tell me when this started happening?
[00:35-00:50] Customer: It started yesterday afternoon.
[00:50-01:10] Agent: I see. And you mentioned you've restarted the router. Did you also check if the cables are properly connected?
[01:10-01:25] Customer: Yes, I checked the cables. They seem fine.
[01:25-01:50] Agent: Okay, let me check your account for any outages in your area. I can see there was some maintenance work yesterday that might have affected your connection. Let me reset your connection from our end.
[01:50-02:10] Agent: I've completed the reset. Could you please restart your router one more time and let me know if the connection is stable?
[02:10-02:30] Customer: Okay, restarting now... It's connecting... looks good so far!
[02:30-02:50] Agent: Excellent! Please monitor it for the next hour. If the issue persists, call us back and reference ticket number TK-12345. Is there anything else I can help you with?
[02:50-03:00] Customer: No, that's it. Thanks for your help!
[03:00-03:10] Agent: You're welcome. Thank you for calling technical support. Have a good day!''',
                'language': 'en',
                'duration_seconds': 190,
                'status': CallStatus.TRANSCRIBED
            },
            {
                'agent': agents[4],  # David Lee - Customer Service
                'transcript': '''[00:00-00:05] Agent: Customer service, David speaking. How may I help you?
[00:05-00:15] Customer: I need to check on the status of my order.
[00:15-00:25] Agent: Of course! May I have your order number please?
[00:25-00:35] Customer: It's ORD-78954.
[00:35-00:50] Agent: Thank you. Let me pull that up... I can see your order was shipped yesterday and is expected to arrive by Friday.
[00:50-01:05] Customer: Great, thank you!
[01:05-01:15] Agent: Is there anything else I can help you with today?
[01:15-01:20] Customer: No, that's all.
[01:20-01:30] Agent: Thank you for calling. Have a wonderful day!''',
                'language': 'en',
                'duration_seconds': 90,
                'status': CallStatus.TRANSCRIBED
            },
        ]
        
        calls = []
        for data in calls_data:
            call = CallRecord.objects.create(
                agent=data['agent'],
                transcript=data['transcript'],
                language=data['language'],
                duration_seconds=data['duration_seconds'],
                status=data['status'],
                call_date=timezone.now()
            )
            calls.append(call)
            self.stdout.write(f"  ✓ Call record for '{data['agent'].name}' created")
        
        return calls

    def _create_sample_evaluations(self, calls, forms, criteria):
        """Create sample evaluations for calls"""
        # Create evaluation for first call (Sales)
        if calls:
            call = calls[0]
            form = forms.get('Sales Call Evaluation') or forms.get('General Call Evaluation')
            
            evaluation = Evaluation.objects.create(
                call=call,
                form=form,
                total_score=87.5,
                overall_feedback="John demonstrated excellent sales skills with a professional and friendly approach. He effectively identified customer needs and provided clear information about the product.",
                strengths="Great greeting, clear communication, efficient problem-solving",
                improvements="Could have offered additional product features or upsell opportunities",
                status=EvaluationStatus.COMPLETED,
                evaluated_at=timezone.now(),
                ai_model_used='llama3.1:8b'
            )
            
            # Add criterion scores
            scores_data = [
                ('Greeting & Introduction', 9, "Excellent greeting with proper introduction and company name."),
                ('Active Listening', 8, "Good listening skills, asked clarifying questions about customer needs."),
                ('Problem Identification', 9, "Quickly understood customer's requirements for specific features."),
                ('Solution Quality', 9, "Provided accurate information about the plan and pricing."),
                ('Communication Clarity', 8, "Clear and concise communication throughout the call."),
                ('Empathy & Professionalism', 8, "Maintained professional and friendly tone."),
                ('Call Closing', 9, "Proper closing with confirmation and offer for further assistance."),
            ]
            
            for criterion_name, score, justification in scores_data:
                if criterion_name in criteria:
                    CriterionScore.objects.create(
                        evaluation=evaluation,
                        criterion=criteria[criterion_name],
                        score=score,
                        max_score=10,
                        ai_justification=justification
                    )
            
            self.stdout.write(f"  ✓ Evaluation for call #{call.id} created")
