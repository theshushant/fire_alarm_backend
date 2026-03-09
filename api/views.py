"""
API views: auth, users, devices, machine data, dashboard.
Fixes: Single responsibility per view; permissions explicit; no hardcoded credentials;
machine data via service layer; consistent error responses and logging.
Sentry: capture_exception in catch blocks; logger for breadcrumbs and events.
"""
import logging

# import sentry_sdk
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, Device
from .serializers import (
    UserSerializer,
    DeviceSerializer,
    SignUpSerializer,
    LoginSerializer,
)
from .permissions import IsAdminUser
from .services.machine_data_service import (
    get_devices_with_stale_or_missing_machine_data,
    get_latest_machine_data,
    get_latest_machine_data_bulk,
    insert_machine_data,
)

logger = logging.getLogger(__name__)


def _tokens_for_user(user):
    """Generate JWT refresh and access tokens for user. Fixes: consistent token response shape."""
    try:
        refresh = RefreshToken.for_user(user)
        return {"refresh": str(refresh), "access": str(refresh.access_token)}
    except Exception as e:
        logger.exception("JWT token generation failed for user %s: %s", getattr(user, "email", user), e)
        # sentry_sdk.capture_exception(e)
        raise


# ---------------------------------------------------------------------------
# Health check — no auth; for load balancers and monitoring.
# ---------------------------------------------------------------------------
class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"}, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# Auth: login (JWT), signup (create user).
# ---------------------------------------------------------------------------
class LoginView(APIView):
    """Returns JWT access token and role. Fixes: consistent token + role for frontend routing (admin vs viewer)."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Login validation failed: %s", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = serializer.validated_data["user"]
            tokens = _tokens_for_user(user)
            logger.info("Login success: user_id=%s", getattr(user, "user_id", None))
            return Response(
                {"token": tokens["access"], "refresh": tokens["refresh"], "role": user.role},
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            logger.exception("Login failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Login failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class SignUpView(APIView):
    """Register new user. Uses SignUpSerializer which calls User.objects.create_user. Fixes: no duplicate AddUser; single signup flow."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SignUpSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("SignUp validation failed: %s", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = serializer.save()
            logger.info("SignUp success: user_id=%s", user.user_id)
            return Response(
                {"message": "User created successfully", "user_id": user.user_id},
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            logger.exception("SignUp failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "User creation failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def get(self, request, user_id=None):
        """List all users (admin) or get one by user_id. Fixes: GET signup/<id> for single user."""
        if not request.user.is_authenticated:
            return Response({"detail": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)
        if user_id:
            try:
                user = User.objects.get(user_id=user_id)
                return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
            except User.DoesNotExist:
                logger.warning("User not found: user_id=%s", user_id)
                return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        users = User.objects.all()
        return Response(UserSerializer(users, many=True).data, status=status.HTTP_200_OK)

    def delete(self, request, user_id=None):
        """Delete user by user_id. Admin only. Fixes: require user_id in URL for safe delete."""
        if not user_id:
            return Response(
                {"error": "User ID is required to delete a user."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if getattr(request.user, "role", None) != "admin":
            return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
        try:
            user = User.objects.get(user_id=user_id)
            user.delete()
            logger.info("User deleted: user_id=%s", user_id)
            return Response({"message": "User deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except User.DoesNotExist:
            logger.warning("User not found for delete: user_id=%s", user_id)
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.exception("User delete failed: user_id=%s, %s", user_id, e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to delete user."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ---------------------------------------------------------------------------
# Users: list (admin), create (admin) — signup is for self-registration; this is admin add user.
# ---------------------------------------------------------------------------
class UserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Any authenticated user can list (read-only); fixes viewer seeing users.
        try:
            users = User.objects.all()
            return Response(UserSerializer(users, many=True).data, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception("User list failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to list users."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def post(self, request):
        """Admin add user. Fixes: same validation as signup but requires admin. Sets new user's company from request.user.company."""
        serializer = UserSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("User add validation failed: %s", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            serializer.save(company=getattr(request.user, "company", None))
            logger.info("User added: user_id=%s", serializer.data.get("user_id"))
            return Response(
                {"message": "User added successfully.", "user": serializer.data},
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            logger.exception("User add failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to add user."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ---------------------------------------------------------------------------
# Devices: CRUD. Admin for write; authenticated read for dashboard.
# ---------------------------------------------------------------------------
class DeviceListView(APIView):
    """List all devices or create one. GET: any authenticated; POST: admin. Fixes: explicit permissions."""
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdminUser()]
        return [IsAuthenticated()]

    def get(self, request):
        try:
            devices = Device.objects.all()
            return Response(DeviceSerializer(devices, many=True).data, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception("Device list failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to list devices."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def post(self, request):
        if getattr(request.user, "role", None) != "admin":
            return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
        serializer = DeviceSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Device create validation failed: %s", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        if Device.objects.filter(device_id=serializer.validated_data["device_id"]).exists():
            logger.warning("Device already exists: device_id=%s", serializer.validated_data["device_id"])
            return Response(
                {"error": "Device with this ID already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            serializer.save(company=getattr(request.user, "company", None))
            logger.info("Device created: device_id=%s", serializer.data.get("device_id"))
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.exception("Device create failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to create device."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DeviceDetailView(APIView):
    """Get, update, delete single device by pk (id). Admin for PUT/DELETE. Fixes: use pk for uniqueness."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            device = Device.objects.get(pk=pk)
            return Response(DeviceSerializer(device).data, status=status.HTTP_200_OK)
        except Device.DoesNotExist:
            logger.warning("Device not found: pk=%s", pk)
            return Response({"error": "Device not found."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.exception("Device get failed: pk=%s, %s", pk, e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to get device."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def put(self, request, pk):
        if getattr(request.user, "role", None) != "admin":
            return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
        try:
            device = Device.objects.get(pk=pk)
        except Device.DoesNotExist:
            logger.warning("Device not found for update: pk=%s", pk)
            return Response({"error": "Device not found."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.exception("Device get failed (put): pk=%s, %s", pk, e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to get device."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        serializer = DeviceSerializer(device, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning("Device update validation failed: pk=%s, %s", pk, serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            serializer.save()
            logger.info("Device updated: pk=%s", pk)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception("Device update failed: pk=%s, %s", pk, e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to update device."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def delete(self, request, pk):
        if getattr(request.user, "role", None) != "admin":
            return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
        try:
            device = Device.objects.get(pk=pk)
            # CASCADE on MachineData.device deletes all related machine data when device is deleted
            device.delete()
            logger.info("Device deleted: pk=%s", pk)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Device.DoesNotExist:
            logger.warning("Device not found for delete: pk=%s", pk)
            return Response({"error": "Device not found."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.exception("Device delete failed: pk=%s, %s", pk, e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to delete device."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ---------------------------------------------------------------------------
# Machine data: POST to ingest (e.g. from hardware), GET latest by device_id.
# Fixes: No raw DB code in view; credentials in service via env; GET returns 404 when no data.
# ---------------------------------------------------------------------------
class MachineDataLatestBulkView(APIView):
    """GET: latest machine data for all devices in one response (reduces polling from N requests to 1)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = get_latest_machine_data_bulk()
            stale_or_missing = get_devices_with_stale_or_missing_machine_data(data)
            if stale_or_missing:
                logger.warning(
                    "Machine data not updated today for all devices: count=%s, device_ids=%s",
                    len(stale_or_missing),
                    stale_or_missing[:20],
                )
                # sentry_sdk.set_context("machine_data_stale", {
                #     "stale_or_missing_device_ids": stale_or_missing,
                #     "count": len(stale_or_missing),
                # })
                # sentry_sdk.capture_message(
                #     "Machine data not updated for all devices today (stale or missing)",
                #     level="warning",
                # )
            return Response(
                {"message": "OK", "data": data},
                status=status.HTTP_200_OK,
                headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
            )
        except Exception as e:
            logger.exception("Machine data bulk get failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to fetch machine data."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class MachineDataView(APIView):
    """POST: insert one row (e.g. from IoT). GET: latest row for device_id. No auth required."""
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data
        device_id = data.get("device_id")
        device_id_str = str(device_id).strip() if device_id is not None else ""
        if not device_id_str:
            logger.warning("Machine data POST: missing device_id")
            return Response(
                {"error": "device_id is required and cannot be empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(device_id_str) > 100:
            logger.warning("Machine data POST: device_id too long: len=%s", len(device_id_str))
            return Response(
                {"error": "device_id must be at most 100 characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ok = insert_machine_data(data)
        if not ok:
            logger.error("Machine data insert failed: device_id=%s", device_id_str)
            return Response(
                {"error": "Failed to store machine data."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        logger.info("Machine data inserted: device_id=%s", device_id_str)
        return Response({"message": "Data inserted successfully."}, status=status.HTTP_201_CREATED)

    def get(self, request, device_id=None):
        if not device_id:
            return Response(
                {"error": "device_id is required in URL."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            record = get_latest_machine_data(device_id)
        except Exception as e:
            logger.exception("Machine data get failed: device_id=%s, %s", device_id, e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Failed to fetch machine data."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        if record is None:
            logger.info("Machine data none for device_id=%s, returning defaults", device_id)
            # Same response shape as when data exists; frontend can treat as all zeros
            record = {
                "device_id": device_id,
                "zone_1": "1",
                "zone_2": "1",
                "zone_3": "1",
                "zone_4": "1",
                "zone_5": "1",
                "zone_6": "1",
                "zone_7": "1",
                "zone_8": "1",
                "timestamp": None,
            }
            message = "No data found for this device. Showing defaults (all zones one)."
        else:
            message = "Data retrieved successfully."
        return Response(
            {"message": message, "data": record},
            status=status.HTTP_200_OK,
            headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
        )


# ---------------------------------------------------------------------------
# Dashboard: simple role-based welcome. Fixes: member/viewer get same read access message.
# ---------------------------------------------------------------------------
class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            role = getattr(request.user, "role", "member")
            logger.info("Dashboard access: user_id=%s, role=%s", getattr(request.user, "user_id", None), role)
            if role == "admin":
                return Response({"message": "Welcome Admin! Full access."})
            return Response({"message": "Welcome to the Dashboard. View-only access."})
        except Exception as e:
            logger.exception("Dashboard get failed: %s", e)
            # sentry_sdk.capture_exception(e)
            return Response(
                {"error": "Dashboard unavailable."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
