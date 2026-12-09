class PermissionSettings {
  bool foregroundLocation;
  bool backgroundLocation;
  bool shareTaskStatusWithFamily;
  bool shareLiveLocationWithFamily;
  bool voiceCallsEnabled;
  bool safeDrivingMode;
  int defaultReminderDistanceM;

  PermissionSettings({
    this.foregroundLocation = true,
    this.backgroundLocation = true,
    this.shareTaskStatusWithFamily = true,
    this.shareLiveLocationWithFamily = false,
    this.voiceCallsEnabled = true,
    this.safeDrivingMode = true,
    this.defaultReminderDistanceM = 300,
  });

  factory PermissionSettings.fromJson(Map<String, dynamic> j) => PermissionSettings(
        foregroundLocation: j['foreground_location'] ?? true,
        backgroundLocation: j['background_location'] ?? true,
        shareTaskStatusWithFamily: j['share_task_status_with_family'] ?? true,
        shareLiveLocationWithFamily: j['share_live_location_with_family'] ?? false,
        voiceCallsEnabled: j['voice_calls_enabled'] ?? true,
        safeDrivingMode: j['safe_driving_mode'] ?? true,
        defaultReminderDistanceM: j['default_reminder_distance_m'] ?? 300,
      );

  Map<String, dynamic> toJson() => {
        'foreground_location': foregroundLocation,
        'background_location': backgroundLocation,
        'share_task_status_with_family': shareTaskStatusWithFamily,
        'share_live_location_with_family': shareLiveLocationWithFamily,
        'voice_calls_enabled': voiceCallsEnabled,
        'safe_driving_mode': safeDrivingMode,
        'default_reminder_distance_m': defaultReminderDistanceM,
      };
}

class AppUser {
  final String id;
  final String name;
  final String email;
  final String? familyGroupId;
  final String familyRole;
  final PermissionSettings permissions;

  AppUser({
    required this.id,
    required this.name,
    required this.email,
    required this.familyGroupId,
    required this.familyRole,
    required this.permissions,
  });

  factory AppUser.fromJson(Map<String, dynamic> j) => AppUser(
        id: j['id'],
        name: j['name'],
        email: j['email'],
        familyGroupId: j['family_group_id'],
        familyRole: j['family_role'] ?? 'Member',
        permissions: PermissionSettings.fromJson(j['permission_settings'] ?? {}),
      );
}

class ShopModel {
  final String id;
  final String name;
  final String category;
  final String address;
  final double latitude;
  final double longitude;
  final bool timingsKnown;
  final Map<String, dynamic> weeklyHours;
  final List<String> closedDays;

  ShopModel({
    required this.id,
    required this.name,
    required this.category,
    required this.address,
    required this.latitude,
    required this.longitude,
    required this.timingsKnown,
    required this.weeklyHours,
    required this.closedDays,
  });

  factory ShopModel.fromJson(Map<String, dynamic> j) => ShopModel(
        id: j['id'],
        name: j['name'],
        category: j['category'] ?? 'Shop',
        address: j['address'],
        latitude: (j['latitude'] as num).toDouble(),
        longitude: (j['longitude'] as num).toDouble(),
        timingsKnown: j['timings_known'] ?? true,
        weeklyHours: Map<String, dynamic>.from(j['weekly_hours'] ?? {}),
        closedDays: List<String>.from(j['closed_days'] ?? []),
      );
}

class TaskModel {
  final String id;
  final String title;
  final List<String> items;
  final String notes;
  final String createdByName;
  final String assignedTo;
  final String shopId;
  final String shopName;
  final double shopLat;
  final double shopLng;
  final bool shopTimingsKnown;
  final String status;
  final int reminderDistanceM;
  final bool isFamilyShared;

  TaskModel({
    required this.id,
    required this.title,
    required this.items,
    required this.notes,
    required this.createdByName,
    required this.assignedTo,
    required this.shopId,
    required this.shopName,
    required this.shopLat,
    required this.shopLng,
    required this.shopTimingsKnown,
    required this.status,
    required this.reminderDistanceM,
    required this.isFamilyShared,
  });

  factory TaskModel.fromJson(Map<String, dynamic> j) => TaskModel(
        id: j['id'],
        title: j['title'],
        items: List<String>.from(j['items'] ?? []),
        notes: j['notes'] ?? '',
        createdByName: j['created_by_name'] ?? 'You',
        assignedTo: j['assigned_to'],
        shopId: j['shop_id'],
        shopName: j['shop_name'],
        shopLat: (j['shop_lat'] as num).toDouble(),
        shopLng: (j['shop_lng'] as num).toDouble(),
        shopTimingsKnown: j['shop_timings_known'] ?? true,
        status: j['status'],
        reminderDistanceM: j['reminder_distance_m'] ?? 300,
        isFamilyShared: j['is_family_shared'] ?? false,
      );
}

class TriggeredAlertModel {
  final String reminderId;
  final String taskId;
  final String shopId;
  final String shopName;
  final String reminderType;
  final String headline;
  final String spokenMessage;
  final List<String> items;
  final double distanceToShopM;
  final double? routeDeviationM;

  TriggeredAlertModel({
    required this.reminderId,
    required this.taskId,
    required this.shopId,
    required this.shopName,
    required this.reminderType,
    required this.headline,
    required this.spokenMessage,
    required this.items,
    required this.distanceToShopM,
    this.routeDeviationM,
  });

  factory TriggeredAlertModel.fromJson(Map<String, dynamic> j) => TriggeredAlertModel(
        reminderId: j['reminder_id'],
        taskId: j['task_id'],
        shopId: j['shop_id'],
        shopName: j['shop_name'],
        reminderType: j['reminder_type'],
        headline: j['headline'],
        spokenMessage: j['spoken_message'],
        items: List<String>.from(j['items'] ?? []),
        distanceToShopM: (j['distance_to_shop_m'] as num).toDouble(),
        routeDeviationM: j['route_deviation_m'] != null ? (j['route_deviation_m'] as num).toDouble() : null,
      );
}

class StreetSpecialtyItemModel {
  final String name;
  final String category;
  final String priceHint;

  StreetSpecialtyItemModel({
    required this.name,
    required this.category,
    required this.priceHint,
  });

  factory StreetSpecialtyItemModel.fromJson(Map<String, dynamic> j) => StreetSpecialtyItemModel(
        name: j['name'],
        category: j['category'] ?? 'Specialty',
        priceHint: j['price_hint'] ?? '',
      );
}

class StreetDiscoveryModel {
  final String streetId;
  final String streetName;
  final String famousFor;
  final String description;
  final String shopId;
  final String shopName;
  final String shopAddress;
  final double distanceToShopM;
  final List<StreetSpecialtyItemModel> recommendedItems;
  final String spokenMessage;

  StreetDiscoveryModel({
    required this.streetId,
    required this.streetName,
    required this.famousFor,
    required this.description,
    required this.shopId,
    required this.shopName,
    required this.shopAddress,
    required this.distanceToShopM,
    required this.recommendedItems,
    required this.spokenMessage,
  });

  factory StreetDiscoveryModel.fromJson(Map<String, dynamic> j) => StreetDiscoveryModel(
        streetId: j['street_id'] ?? j['id'],
        streetName: j['street_name'],
        famousFor: j['famous_for'],
        description: j['description'] ?? '',
        shopId: j['shop_id'],
        shopName: j['shop_name'],
        shopAddress: j['shop_address'] ?? '',
        distanceToShopM: ((j['distance_to_shop_m'] ?? j['distance_m'] ?? 0) as num).toDouble(),
        recommendedItems: (j['recommended_items'] as List? ?? [])
            .map((e) => StreetSpecialtyItemModel.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
        spokenMessage: j['spoken_message'] ?? '',
      );
}
