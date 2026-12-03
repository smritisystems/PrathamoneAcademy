# /**
#  * @file        __init__.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.models
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-03
#  * @updated     2026-12-03
#  *
#  * @description SQLAlchemy ORM models package exporting all database entity definitions.
#  */

from app.models.institution import Institution, InstitutionBranch, BranchDigestSnapshot
from app.models.academic_year import AcademicYear
from app.models.board import Board
from app.models.user import User, Role, Permission, AuditLog, RevokedToken
from app.models.standard import Standard
from app.models.division import Division
from app.models.student import Student, Guardian, StudentLifecycleLog
from app.models.enrollment import StudentEnrollment
from app.models.subject import Subject, CanonicalSubject, SubjectMapping, SubjectLegacyMapping
from app.models.fee import (
    FeeCategory, FeeStructure, StudentFeeAssignment,
    FeeInvoice, FeeInvoiceItem, FeeInvoiceInstallment,
    FeeConcessionType, StudentConcessionApplication, FeeConcessionAllocation,
    SponsorSettlement
)
from app.models.payment import (
    Payment,
    PaymentAllocation,
    PaymentReceipt,
    Refund,
    RefundAllocation,
)
from app.models.attendance import Attendance
from app.models.exam import Examination, ExamMark
from app.models.portal import (
    TimetableEntry, StudyMaterial, Announcement, StudentDocument
)
from app.models.library import (
    LibraryCollection,
    LibraryCollectionItem,
    LibraryResourceScope,
    LibraryReadingProgress,
    LibraryBookmark,
    LibraryAnnotation,
    LibraryAccessLog,
)
from app.models.import_log import FeeRegisterImport, DataImportLog
from app.models.staff import (
    StaffProfile, StaffDocument, TeacherAssignment,
    StaffAttendance, StaffLeave, StaffLeaveBalance, StaffGeneratedDocument,
    StaffBankAccount, StaffKeyContact
)
from app.models.settings import (
    InstitutionSetting, LookupItem, SettingAuditLog
)
from app.models.device import UserDevice
from app.models.release import SystemRelease
from app.models.communication import (
    MessageTemplate, CommunicationLog, SharedDocumentToken
)
from app.models.teacher_payroll import (
    TeacherPaymentProfile, TeacherRateHistory, TeacherContractMilestone,
    TeachingSession, TeacherPayroll, TeacherPaymentVoucher
)
from app.models.codex import (
    CodexConfig, CodexMappingProfile, CodexMappingVersion,
    CodexScopeAssignment, CodexAuditLog, CodexTemporaryToken
)
from app.models.crm import (
    Lead, LeadFollowUp, LeadDemoClass
)
from app.models.training import (
    TrainingEnvironmentConfig, TrainingSession, TrainingResetLog
)
from app.models.navigation import (
    UserNavigationPreference, UserNavigationActivity
)
from app.models.homework import (
    HomeworkAssignment, StudentHomeworkRecord, HomeworkAuditLog, HomeworkFile
)
from app.models.eduboard import (
    EduBoard, EduBoardPage, EduBoardRevision, EduBoardAttachment
)
from app.models.help import (
    HelpCategory, HelpArticle, HelpArticleRevision,
    SupportRequest, SupportRequestComment
)
from app.models.report_book import (
    ReportBookTemplate, ReportBookGeneration, ReportBookGenerationEvent
)
from app.models.chat import (
    ChatRoom, ChatParticipant, ChatMessage
)
from app.models.planning import (
    Activity, ActivityAssignee, ActivityAttachment, ActivityReference,
    ActivityRecurrenceException,
)
from app.models.finance import (
    ExpenseCategory, Expense, CashRegister, DailyCashRegister, CashTransaction
)
from app.models.budgeting import (
    BudgetPlan, BudgetLineItem, ForecastScenario, ForecastPeriodProjection
)
from app.models.version_history import SystemVersionHistory


__all__ = [
    "Institution",
    "InstitutionBranch",
    "AcademicYear",
    "Board",
    "User",
    "Role",
    "Permission",
    "AuditLog",
    "RevokedToken",
    "Standard",
    "Division",
    "Student",
    "Guardian",
    "StudentLifecycleLog",
    "StudentEnrollment",
    "Subject",
    "CanonicalSubject",
    "SubjectMapping",
    "SubjectLegacyMapping",
    "FeeCategory",
    "FeeStructure",
    "StudentFeeAssignment",
    "FeeInvoice",
    "FeeInvoiceItem",
    "FeeInvoiceInstallment",
    "FeeConcessionType",
    "StudentConcessionApplication",
    "FeeConcessionAllocation",
    "SponsorSettlement",
    "Payment",
    "PaymentAllocation",
    "PaymentReceipt",
    "Refund",
    "RefundAllocation",
    "Attendance",
    "Examination",
    "ExamMark",
    "TimetableEntry",
    "StudyMaterial",
    "LibraryCollection",
    "LibraryCollectionItem",
    "LibraryResourceScope",
    "LibraryReadingProgress",
    "LibraryBookmark",
    "LibraryAnnotation",
    "LibraryAccessLog",
    "Announcement",
    "StudentDocument",
    "FeeRegisterImport",
    "DataImportLog",
    "StaffProfile",
    "StaffDocument",
    "TeacherAssignment",
    "StaffAttendance",
    "StaffLeave",
    "StaffLeaveBalance",
    "StaffGeneratedDocument",
    "StaffBankAccount",
    "StaffKeyContact",
    "InstitutionSetting",
    "LookupItem",
    "SettingAuditLog",
    "UserDevice",
    "MessageTemplate",
    "CommunicationLog",
    "SharedDocumentToken",
    "SystemRelease",
    "TeacherPaymentProfile",
    "TeacherRateHistory",
    "TeacherContractMilestone",
    "TeachingSession",
    "TeacherPayroll",
    "TeacherPaymentVoucher",
    "CodexConfig",
    "CodexMappingProfile",
    "CodexMappingVersion",
    "CodexScopeAssignment",
    "CodexAuditLog",
    "CodexTemporaryToken",
    "Lead",
    "LeadFollowUp",
    "LeadDemoClass",
    "TrainingEnvironmentConfig",
    "TrainingSession",
    "TrainingResetLog",
    "UserNavigationPreference",
    "UserNavigationActivity",
    "HomeworkAssignment",
    "StudentHomeworkRecord",
    "HomeworkAuditLog",
    "HomeworkFile",
    "EduBoard",
    "EduBoardPage",
    "EduBoardRevision",
    "EduBoardAttachment",
    "HelpCategory",
    "HelpArticle",
    "HelpArticleRevision",
    "SupportRequest",
    "SupportRequestComment",
    "ReportBookTemplate",
    "ReportBookGeneration",
    "ReportBookGenerationEvent",
    "ChatRoom",
    "ChatParticipant",
    "ChatMessage",
    "Activity",
    "ActivityAssignee",
    "ActivityAttachment",
    "ActivityReference",
    "ActivityRecurrenceException",
    "ExpenseCategory",
    "Expense",
    "CashRegister",
    "DailyCashRegister",
    "CashTransaction",
    "BudgetPlan",
    "BudgetLineItem",
    "ForecastScenario",
    "ForecastPeriodProjection",
    "SystemVersionHistory",
]

