from repositories.UserRepository import UserRepository
from repositories.FeatureFlagRepository import FeatureFlagRepository
from repositories.ExperimentRepository import ExperimentRepository
from repositories.VariantRepository import VariantRepository
from repositories.GuardrailRepository import GuardrailRepository
from repositories.GuardrailHistoryRepository import GuardrailHistoryRepository
from repositories.ReviewHistoryRepository import ReviewHistoryRepository
from repositories.DecisionRepository import DecisionRepository
from repositories.EventRepository import EventRepository
from repositories.EventTypeRepository import EventTypeRepository
from repositories.MetricRepository import MetricRepository
from core.password_hasher import PasswordHasher
from core.jwt_service import JwtService
from services.UserService import UserService
from services.FeatureFlagService import FeatureFlagService
from services.ExperimentService import ExperimentService
from services.DecisionService import DecisionService
from services.EventTypeService import EventTypeService
from services.EventService import EventService
from services.ReportService import ReportService
from services.MetricService import MetricService
from services.GuardrailService import GuardrailService
from services.GuardrailChecker import GuardrailChecker
from core.config import SECRET_KEY, MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT, SERIES_EXPERIMENT_LIMIT, SERIES_LOOKBACK_DAYS, \
    REST_COOLDOWN_DAYS

password_hasher = PasswordHasher()
jwt_service = JwtService(SECRET_KEY)

user_repo = UserRepository()
user_service = UserService(user_repo, password_hasher, jwt_service)

feature_flag_repo = FeatureFlagRepository()
feature_flag_service = FeatureFlagService(feature_flag_repo)

experiment_repo = ExperimentRepository()
variant_repo = VariantRepository()
guardrail_repo = GuardrailRepository()
guardrail_history_repo = GuardrailHistoryRepository()
review_history_repo = ReviewHistoryRepository()
decision_repo = DecisionRepository()
event_repo = EventRepository()
event_type_repo = EventTypeRepository()

experiment_service = ExperimentService(
    experiment_repo,
    feature_flag_repo,
    variant_repo,
    guardrail_repo,
    review_history_repo,
    user_repo,
)

decision_service = DecisionService(
    feature_flag_repo,
    experiment_repo,
    variant_repo,
    decision_repo,
    MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT,
    SERIES_EXPERIMENT_LIMIT,
    SERIES_LOOKBACK_DAYS,
    REST_COOLDOWN_DAYS,
    SECRET_KEY
)

event_type_service = EventTypeService(event_type_repo)
event_service = EventService(event_repo, event_type_repo, decision_repo)

metric_repo = MetricRepository()
metric_service = MetricService(metric_repo, event_type_repo)

report_service = ReportService(
    experiment_repo=experiment_repo,
    variant_repo=variant_repo,
    decision_repo=decision_repo,
    event_repo=event_repo,
    metric_repo=metric_repo,
    event_type_repo=event_type_repo,
)

guardrail_service = GuardrailService(
    guardrail_repo=guardrail_repo,
    guardrail_history_repo=guardrail_history_repo,
    experiment_repo=experiment_repo,
    metric_repo=metric_repo,
)

guardrail_checker = GuardrailChecker(
    guardrail_repo=guardrail_repo,
    guardrail_history_repo=guardrail_history_repo,
    experiment_repo=experiment_repo,
    metric_repo=metric_repo,
    decision_repo=decision_repo,
    event_repo=event_repo,
    event_type_repo=event_type_repo,
    variant_repo=variant_repo,
)
