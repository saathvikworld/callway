/* Standalone Browser Engine for GitHub Pages / static hosting when no FastAPI server is present. */
(function () {
  const STORAGE_KEY = "callway_static_db_v1";

  function defaultWeeklyHours(open = "07:00", close = "21:30", sunClose = "20:00") {
    const days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
    const out = {};
    days.forEach((d) => {
      out[d] = { open, close: d === "sunday" ? sunClose : close, closed: false };
    });
    return out;
  }

  function createSeedDb() {
    const now = new Date().toISOString();
    const defaultPerms = {
      foreground_location: true,
      background_location: true,
      share_task_status_with_family: true,
      share_live_location_with_family: false,
      voice_calls_enabled: true,
      safe_driving_mode: true,
      default_reminder_distance_m: 300,
    };

    return {
      families: [
        { id: "fam-sharma-001", name: "Home Family Group", invite_code: "HOME2026", created_by: "usr-mom-001", created_at: now },
      ],
      users: [
        {
          id: "usr-student-001",
          name: "Aarav (Student)",
          email: "student@aicalling.app",
          password: "student123",
          family_group_id: "fam-sharma-001",
          family_role: "Son",
          permission_settings: { ...defaultPerms },
          created_at: now,
        },
        {
          id: "usr-mom-001",
          name: "Mom",
          email: "mom@aicalling.app",
          password: "mom12345",
          family_group_id: "fam-sharma-001",
          family_role: "Mom",
          permission_settings: { ...defaultPerms },
          created_at: now,
        },
      ],
      shops: [
        {
          id: "shop-grocery-main",
          name: "FreshMart Grocery Store",
          category: "Grocery",
          address: "100 Feet Rd, Main College-Home Corridor",
          latitude: 12.9716,
          longitude: 77.6412,
          timings_known: true,
          weekly_hours: defaultWeeklyHours("07:00", "21:30", "20:00"),
          closed_days: [],
          special_hours: {},
          created_at: now,
        },
        {
          id: "shop-roasters-100ft",
          name: "100ft Artisan Coffee & Bakery",
          category: "Cafe & Bakery",
          address: "100 Feet Rd, Opposite FreshMart",
          latitude: 12.9718,
          longitude: 77.6410,
          timings_known: true,
          weekly_hours: defaultWeeklyHours("07:30", "22:00", "21:30"),
          closed_days: [],
          special_hours: {},
          created_at: now,
        },
        {
          id: "shop-stationery-early",
          name: "Campus Stationery & Books",
          category: "Stationery",
          address: "12th Main Junction, Near College Gate",
          latitude: 12.9758,
          longitude: 77.6380,
          timings_known: true,
          weekly_hours: defaultWeeklyHours("08:30", "19:00", "14:00"),
          closed_days: ["sunday"],
          special_hours: {},
          created_at: now,
        },
        {
          id: "shop-pharmacy-24",
          name: "MedPlus Care Pharmacy",
          category: "Pharmacy",
          address: "CMH Road Crossing",
          latitude: 12.9682,
          longitude: 77.6445,
          timings_known: true,
          weekly_hours: defaultWeeklyHours("08:00", "22:30", "22:00"),
          closed_days: [],
          special_hours: {},
          created_at: now,
        },
      ],
      tasks: [
        {
          id: "task-seed-groceries",
          title: "Buy Evening Groceries",
          items: ["Milk (2 litres)", "Eggs (1 dozen)", "Fresh Vegetables"],
          notes: "Pick up on your way back from college before going home.",
          created_by: "usr-mom-001",
          assigned_to: "usr-student-001",
          family_group_id: "fam-sharma-001",
          shop_id: "shop-grocery-main",
          status: "pending",
          reminder_distance_m: 300,
          is_family_shared: true,
          created_at: now,
          completed_at: null,
        },
        {
          id: "task-seed-notebooks",
          title: "Purchase Lab Notebooks",
          items: ["200-page A4 Notebooks (3)", "Blue Gel Pens"],
          notes: "Closes early at 7 PM!",
          created_by: "usr-student-001",
          assigned_to: "usr-student-001",
          family_group_id: null,
          shop_id: "shop-stationery-early",
          status: "pending",
          reminder_distance_m: 300,
          is_family_shared: false,
          created_at: now,
          completed_at: null,
        },
      ],
      routes: [
        {
          id: "route-college-home",
          user_id: "usr-student-001",
          name: "College to Home (Usual Route)",
          start_name: "Engineering College",
          start_lat: 12.9800,
          start_lng: 77.6350,
          end_name: "Home",
          end_lat: 12.9620,
          end_lng: 77.6500,
          waypoints: [
            { lat: 12.9800, lng: 77.6350 },
            { lat: 12.9758, lng: 77.6380 },
            { lat: 12.9716, lng: 77.6412 },
            { lat: 12.9682, lng: 77.6445 },
            { lat: 12.9620, lng: 77.6500 },
          ],
          status: "active",
          created_at: now,
        },
      ],
      streets: [
        {
          id: "street-100ft-indiranagar",
          street_name: "100 Feet Road, Indiranagar",
          famous_for: "Fresh Filter Coffee, Organic A2 Farm Dairy & Artisanal Bakery",
          description: "A lively food & local market stretch famous for freshly roasted filter coffee blends, organic dairy, and warm sourdough loaves.",
          recommended_items: [
            { name: "Fresh Filter Coffee Powder (250g)", category: "Beverages", price_hint: "₹280" },
            { name: "Organic A2 Farm Milk (1L)", category: "Dairy", price_hint: "₹95" },
            { name: "Artisanal Sourdough Loaf", category: "Bakery", price_hint: "₹160" },
            { name: "Homemade Mysore Pak Box", category: "Sweets", price_hint: "₹220" },
          ],
          shop_id: "shop-grocery-main",
          shop_ids: ["shop-grocery-main", "shop-roasters-100ft"],
          center_lat: 12.9716,
          center_lng: 77.6412,
          radius_m: 160,
          waypoints: [
            { lat: 12.9735, lng: 77.6396 },
            { lat: 12.9716, lng: 77.6412 },
            { lat: 12.9708, lng: 77.6419 },
          ],
          created_at: now,
        },
        {
          id: "street-12th-main-books",
          street_name: "12th Main College Junction",
          famous_for: "Academic Reference Books, Japanese Gel Pens & Sketchbooks",
          description: "Known among college students for specialty stationery, fine-tip pens, drafting tools, and engineering notebooks.",
          recommended_items: [
            { name: "Japanese 0.5mm Gel Pen Pack", category: "Stationery", price_hint: "₹180" },
            { name: "Hardbound Dotted Sketchbook", category: "Books", price_hint: "₹240" },
            { name: "A4 Engineering Graph Pad", category: "Stationery", price_hint: "₹110" },
          ],
          shop_id: "shop-stationery-early",
          shop_ids: ["shop-stationery-early"],
          center_lat: 12.9758,
          center_lng: 77.6380,
          radius_m: 160,
          waypoints: [
            { lat: 12.9768, lng: 77.6371 },
            { lat: 12.9758, lng: 77.6380 },
          ],
          created_at: now,
        },
        {
          id: "street-cmh-wellness",
          street_name: "CMH Road Wellness Crossing",
          famous_for: "Ayurvedic Herbal Teas, Immunity Tonics & Travel First-Aid Kits",
          description: "Trusted neighbourhood wellness corner stocked with herbal infusions, natural remedies, and travel care kits.",
          recommended_items: [
            { name: "Tulsi Ginger Herbal Tea", category: "Wellness", price_hint: "₹195" },
            { name: "Compact Travel First-Aid Kit", category: "Care", price_hint: "₹320" },
            { name: "Electrolyte Hydration Pack", category: "Health", price_hint: "₹140" },
          ],
          shop_id: "shop-pharmacy-24",
          shop_ids: ["shop-pharmacy-24"],
          center_lat: 12.9682,
          center_lng: 77.6445,
          radius_m: 160,
          waypoints: [],
          created_at: now,
        },
      ],
      reminders: [],
      street_alerts: [],
      street_orders: [],
      journey_states: {},
    };
  }

  function loadDb() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) return JSON.parse(raw);
    } catch (_) {}
    const db = createSeedDb();
    saveDb(db);
    return db;
  }

  function saveDb(db) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(db));
  }

  function haversineM(lat1, lng1, lat2, lng2) {
    const R = 6371000;
    const rad = Math.PI / 180;
    const dLat = (lat2 - lat1) * rad;
    const dLng = (lng2 - lng1) * rad;
    const a =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLng / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(Math.max(0, 1 - a)));
  }

  function pointToSegM(pLat, pLng, aLat, aLng, bLat, bLng) {
    const R = 6371000;
    const rad = Math.PI / 180;
    const cosRef = Math.cos(aLat * rad);
    const px = (pLng - aLng) * rad * R * cosRef;
    const py = (pLat - aLat) * rad * R;
    const bx = (bLng - aLng) * rad * R * cosRef;
    const by = (bLat - aLat) * rad * R;
    const lenSq = bx * bx + by * by;
    if (lenSq <= 1e-9) return Math.hypot(px, py);
    const t = Math.max(0, Math.min(1, (px * bx + py * by) / lenSq));
    return Math.hypot(px - t * bx, py - t * by);
  }

  function pointToPolylineM(lat, lng, waypoints) {
    if (!waypoints || !waypoints.length) return 0;
    if (waypoints.length === 1) return haversineM(lat, lng, waypoints[0].lat, waypoints[0].lng);
    let best = Infinity;
    for (let i = 0; i < waypoints.length - 1; i++) {
      const d = pointToSegM(lat, lng, waypoints[i].lat, waypoints[i].lng, waypoints[i + 1].lat, waypoints[i + 1].lng);
      if (d < best) best = d;
    }
    return best;
  }

  function formatItems(items) {
    const c = (items || []).filter(Boolean);
    if (!c.length) return "your planned items";
    if (c.length === 1) return c[0];
    if (c.length === 2) return `${c[0]} and ${c[1]}`;
    return `${c.slice(0, -1).join(", ")}, and ${c[c.length - 1]}`;
  }

  function assessShopHours(shop, nowDt, etaMin) {
    const etaDt = new Date(nowDt.getTime() + etaMin * 60000);
    const hh = String(etaDt.getHours()).padStart(2, "0");
    const mm = String(etaDt.getMinutes()).padStart(2, "0");
    const etaStr = `${hh}:${mm}`;
    if (!shop.timings_known) {
      return { status: "timings_unknown", close: null, etaStr };
    }
    const dayNames = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
    const dayKey = dayNames[etaDt.getDay()];
    if ((shop.closed_days || []).includes(dayKey)) {
      return { status: "shop_closed", close: null, etaStr };
    }
    const cfg = shop.weekly_hours?.[dayKey];
    if (!cfg || cfg.closed) return { status: "shop_closed", close: cfg?.close || null, etaStr };

    const [oh, om] = cfg.open.split(":").map(Number);
    const [ch, cm] = cfg.close.split(":").map(Number);
    const etaMins = etaDt.getHours() * 60 + etaDt.getMinutes();
    const openMins = oh * 60 + om;
    const closeMins = ch * 60 + cm;
    if (etaMins < openMins || etaMins >= closeMins) {
      return { status: "shop_closed", close: cfg.close, etaStr };
    }
    if (closeMins - etaMins <= 20) {
      return { status: "shop_closing_soon", close: cfg.close, etaStr };
    }
    return { status: "open", close: cfg.close, etaStr };
  }

  function hydrateTask(db, t) {
    const creator = db.users.find((u) => u.id === t.created_by);
    const assignee = db.users.find((u) => u.id === t.assigned_to);
    const shop = db.shops.find((s) => s.id === t.shop_id);
    return {
      ...t,
      created_by_name: creator ? creator.name : "User",
      assigned_to_name: assignee ? assignee.name : "User",
      shop_name: shop ? shop.name : "Shop",
      shop_address: shop ? shop.address : "",
      shop_lat: shop ? shop.latitude : 0,
      shop_lng: shop ? shop.longitude : 0,
      shop_timings_known: shop ? shop.timings_known : true,
    };
  }

  function getAuthUser(db, token) {
    if (!token || !token.startsWith("static:")) return null;
    const uid = token.slice(7);
    return db.users.find((u) => u.id === uid) || null;
  }

  window.CallWayStaticEngine = {
    handle(path, options, token) {
      const db = loadDb();
      const method = (options.method || "GET").toUpperCase();
      const body = options.body ? JSON.parse(options.body) : {};
      const cleanPath = path.split("?")[0];

      if (cleanPath === "/api/auth/login" && method === "POST") {
        const user = db.users.find((u) => u.email.toLowerCase() === body.email.trim().toLowerCase() && u.password === body.password);
        if (!user) throw new Error("Invalid email or password");
        return { access_token: `static:${user.id}`, token_type: "bearer", user };
      }

      if (cleanPath === "/api/auth/register" && method === "POST") {
        const email = body.email.trim().toLowerCase();
        if (db.users.some((u) => u.email.toLowerCase() === email)) throw new Error("Email is already registered");
        const user = {
          id: `usr-${Math.random().toString(16).slice(2, 10)}`,
          name: body.name.trim(),
          email,
          password: body.password,
          family_group_id: null,
          family_role: body.family_role || "Member",
          permission_settings: {
            foreground_location: true,
            background_location: true,
            share_task_status_with_family: true,
            share_live_location_with_family: false,
            voice_calls_enabled: true,
            safe_driving_mode: true,
            default_reminder_distance_m: 300,
          },
          created_at: new Date().toISOString(),
        };
        db.users.push(user);
        saveDb(db);
        return { access_token: `static:${user.id}`, token_type: "bearer", user };
      }

      const me = getAuthUser(db, token);
      if (!me) throw new Error("Not authenticated");

      if (cleanPath === "/api/auth/me") return me;

      if (cleanPath === "/api/auth/permissions" && method === "PUT") {
        me.permission_settings = { ...me.permission_settings, ...body };
        saveDb(db);
        return me;
      }

      if (cleanPath === "/api/shops" && method === "GET") return db.shops;

      if (cleanPath === "/api/shops" && method === "POST") {
        const shop = {
          id: `shop-${Math.random().toString(16).slice(2, 10)}`,
          name: body.name,
          category: body.category || "Grocery",
          address: body.address,
          latitude: body.latitude,
          longitude: body.longitude,
          timings_known: body.timings_known !== false,
          weekly_hours: defaultWeeklyHours(),
          closed_days: [],
          special_hours: {},
          created_at: new Date().toISOString(),
        };
        db.shops.unshift(shop);
        saveDb(db);
        return shop;
      }

      if (cleanPath.startsWith("/api/shops/") && cleanPath.endsWith("/timings") && method === "PUT") {
        const sid = cleanPath.split("/")[3];
        const shop = db.shops.find((s) => s.id === sid);
        if (!shop) throw new Error("Shop not found");
        shop.timings_known = body.timings_known;
        shop.weekly_hours = body.weekly_hours;
        shop.closed_days = body.closed_days || [];
        shop.special_hours = body.special_hours || {};
        saveDb(db);
        return shop;
      }

      if (cleanPath === "/api/tasks" && method === "GET") {
        return db.tasks
          .filter((t) => t.assigned_to === me.id || t.created_by === me.id || (me.family_group_id && t.family_group_id === me.family_group_id))
          .map((t) => hydrateTask(db, t));
      }

      if (cleanPath === "/api/tasks" && method === "POST") {
        const assignedTo = body.assigned_to || me.id;
        const isFamily = assignedTo !== me.id;
        const t = {
          id: `task-${Math.random().toString(16).slice(2, 10)}`,
          title: body.title,
          items: body.items || [],
          notes: body.notes || "",
          created_by: me.id,
          assigned_to: assignedTo,
          family_group_id: isFamily ? me.family_group_id : null,
          shop_id: body.shop_id,
          status: "pending",
          reminder_distance_m: body.reminder_distance_m || 300,
          is_family_shared: isFamily,
          created_at: new Date().toISOString(),
          completed_at: null,
        };
        db.tasks.unshift(t);
        saveDb(db);
        return hydrateTask(db, t);
      }

      if (cleanPath.startsWith("/api/tasks/") && method === "PATCH") {
        const tid = cleanPath.split("/")[3];
        const t = db.tasks.find((x) => x.id === tid);
        if (!t) throw new Error("Task not found");
        Object.assign(t, body);
        t.completed_at = t.status === "completed" ? new Date().toISOString() : null;
        saveDb(db);
        return hydrateTask(db, t);
      }

      if (cleanPath.startsWith("/api/tasks/") && method === "DELETE") {
        const tid = cleanPath.split("/")[3];
        db.tasks = db.tasks.filter((x) => x.id !== tid);
        saveDb(db);
        return null;
      }

      if (cleanPath === "/api/routes") return db.routes;

      if (cleanPath === "/api/family") {
        if (!me.family_group_id) return { family: null };
        const fam = db.families.find((f) => f.id === me.family_group_id);
        const members = db.users.filter((u) => u.family_group_id === me.family_group_id).map((m) => ({
          id: m.id,
          name: m.name,
          email: m.email,
          family_role: m.family_role,
        }));
        return { family: fam ? { ...fam, members } : null };
      }

      if (cleanPath === "/api/family/create" && method === "POST") {
        const fam = {
          id: `fam-${Math.random().toString(16).slice(2, 10)}`,
          name: body.name,
          invite_code: Math.random().toString(36).slice(2, 8).toUpperCase(),
          created_by: me.id,
          created_at: new Date().toISOString(),
        };
        db.families.push(fam);
        me.family_group_id = fam.id;
        saveDb(db);
        return { family: { ...fam, members: [me] } };
      }

      if (cleanPath === "/api/family/join" && method === "POST") {
        const fam = db.families.find((f) => f.invite_code.toUpperCase() === body.invite_code.trim().toUpperCase());
        if (!fam) throw new Error("Invalid family invite code");
        me.family_group_id = fam.id;
        saveDb(db);
        return { family: fam };
      }

      if (cleanPath === "/api/streets" && method === "GET") {
        return db.streets.map((st) => {
          const shop = db.shops.find((s) => s.id === st.shop_id);
          return {
            ...st,
            shop_name: shop?.name || "Shop",
            shop_address: shop?.address || "",
            shop_lat: shop?.latitude || st.center_lat,
            shop_lng: shop?.longitude || st.center_lng,
          };
        });
      }

      if (cleanPath === "/api/streets/purchases" && method === "GET") return db.street_orders;

      if (cleanPath === "/api/streets/purchase" && method === "POST") {
        const st = db.streets.find((s) => s.id === body.street_id);
        const shop = db.shops.find((s) => s.id === body.shop_id);
        let taskId = null;
        if (body.create_task) {
          taskId = `task-${Math.random().toString(16).slice(2, 10)}`;
          db.tasks.unshift({
            id: taskId,
            title: `Street Pick: ${st.street_name}`,
            items: body.selected_items,
            notes: `Famous specialty on ${st.street_name}`,
            created_by: me.id,
            assigned_to: me.id,
            family_group_id: null,
            shop_id: shop.id,
            status: "pending",
            reminder_distance_m: 300,
            is_family_shared: false,
            created_at: new Date().toISOString(),
            completed_at: null,
          });
        }
        const order = {
          id: `sord-${Math.random().toString(16).slice(2, 10)}`,
          user_id: me.id,
          street_id: st.id,
          street_name: st.street_name,
          shop_id: shop.id,
          shop_name: shop.name,
          selected_items: body.selected_items,
          notes: body.notes || "",
          status: body.create_task ? "added_to_stop_tasks" : "confirmed",
          task_id: taskId,
          created_at: new Date().toISOString(),
        };
        db.street_orders.unshift(order);
        saveDb(db);
        return order;
      }

      if (cleanPath === "/api/journey/reset-session" && method === "POST") {
        db.journey_states = {};
        db.street_alerts = [];
        db.reminders = [];
        saveDb(db);
        return null;
      }

      if (cleanPath === "/api/journey/reminders" && method === "GET") return db.reminders;

      if (cleanPath.startsWith("/api/journey/reminders/") && cleanPath.endsWith("/acknowledge") && method === "POST") {
        const rid = cleanPath.split("/")[4];
        const r = db.reminders.find((x) => x.id === rid);
        if (!r) throw new Error("Reminder not found");
        r.acknowledgement_status = body.acknowledgement_status;
        r.acknowledged_at = new Date().toISOString();
        if (body.mark_task_completed) {
          const t = db.tasks.find((x) => x.id === r.task_id);
          if (t) {
            t.status = "completed";
            t.completed_at = new Date().toISOString();
          }
        }
        saveDb(db);
        return r;
      }

      if (cleanPath === "/api/journey/telemetry" && method === "POST") {
        if (!me.permission_settings.foreground_location) {
          return { tracking_enabled: false, alerts: [], street_discoveries: [] };
        }
        const nowDt = body.current_time_iso ? new Date(body.current_time_iso) : new Date();
        const route = db.routes.find((r) => r.status === "active") || null;
        let devM = null;
        let isOffRoute = false;
        let streak = 0;

        if (route) {
          devM = Math.round(pointToPolylineM(body.latitude, body.longitude, route.waypoints) * 10) / 10;
          isOffRoute = devM >= 250;
          const prev = db.journey_states[route.id] || 0;
          streak = isOffRoute ? prev + 1 : 0;
          db.journey_states[route.id] = streak;
        }

        const pending = db.tasks.filter((t) => t.assigned_to === me.id && t.status === "pending");
        const alerts = [];
        let nearest = null;

        for (const task of pending) {
          const shop = db.shops.find((s) => s.id === task.shop_id);
          if (!shop) continue;
          const distM = haversineM(body.latitude, body.longitude, shop.latitude, shop.longitude);
          if (nearest === null || distM < nearest) nearest = distM;
          const etaMin = distM <= 10 ? 0 : distM / Math.max(body.speed_mps || 6.1, 2.0) / 60;
          const sched = assessShopHours(shop, nowDt, etaMin);
          const shopOnRoute = route ? pointToPolylineM(shop.latitude, shop.longitude, route.waypoints) <= 300 : false;

          let rType = null;
          if (route && isOffRoute && streak >= 2 && shopOnRoute && distM > 320) {
            rType = "route_changed";
          } else if (distM <= (task.reminder_distance_m || 300)) {
            rType = sched.status === "open" ? "approaching_shop" : sched.status;
          } else if (distM <= 2500 && (sched.status === "shop_closed" || sched.status === "shop_closing_soon")) {
            rType = sched.status;
          }

          if (!rType) continue;
          const dedupeKey = `${rType}:${task.id}`;
          if (db.reminders.some((r) => r.dedupe_key === dedupeKey && nowDt.getTime() - new Date(r.trigger_time).getTime() < 600000)) {
            continue;
          }

          const itemsTxt = formatItems(task.items);
          const firstName = me.name.split(" ")[0];
          let headline = `Approaching ${shop.name}`;
          let spoken = `Hello ${firstName}! You are approaching ${shop.name}. You have ${itemsTxt} pending (${Math.round(distM)} metres ahead).`;
          if (rType === "route_changed") {
            headline = `Route Changed — May Miss ${shop.name}`;
            spoken = `Hello ${firstName}! You have changed your usual route today. ${shop.name} is on your previous route, so you may miss ${itemsTxt}.`;
          } else if (rType === "shop_closed") {
            headline = `${shop.name} May Be Closed`;
            spoken = `Hello ${firstName}. ${shop.name} closes at ${sched.close || "closing time"}. Your estimated arrival is ${sched.etaStr}. The shop may be closed when you reach it.`;
          } else if (rType === "timings_unknown") {
            headline = `Confirm Timings for ${shop.name}`;
            spoken = `Hello ${firstName}. Opening hours for ${shop.name} are not saved yet. Please confirm its timings.`;
          }

          const remId = `rem-${Math.random().toString(16).slice(2, 10)}`;
          db.reminders.unshift({
            id: remId,
            user_id: me.id,
            task_id: task.id,
            task_title: task.title,
            shop_id: shop.id,
            shop_name: shop.name,
            reminder_type: rType,
            message: spoken,
            trigger_lat: body.latitude,
            trigger_lng: body.longitude,
            trigger_time: nowDt.toISOString(),
            acknowledgement_status: "unacknowledged",
            dedupe_key: dedupeKey,
          });
          alerts.push({
            reminder_id: remId,
            task_id: task.id,
            shop_id: shop.id,
            shop_name: shop.name,
            reminder_type: rType,
            headline,
            spoken_message: spoken,
            items: task.items,
            distance_to_shop_m: Math.round(distM * 10) / 10,
            eta_minutes: Math.round(etaMin * 10) / 10,
            shop_closing_time: sched.close,
            route_deviation_m: rType === "route_changed" ? devM : null,
            created_at: nowDt.toISOString(),
          });
        }

        const streetDiscoveries = [];
        for (const st of db.streets) {
          const distSt = st.waypoints && st.waypoints.length >= 2
            ? pointToPolylineM(body.latitude, body.longitude, st.waypoints)
            : haversineM(body.latitude, body.longitude, st.center_lat, st.center_lng);
          if (distSt > st.radius_m) continue;
          if (db.street_alerts.some((sa) => sa.street_id === st.id && nowDt.getTime() - new Date(sa.trigger_time).getTime() < 900000)) {
            continue;
          }
          const shopIds = [...new Set([st.shop_id, ...(st.shop_ids || [])])];
          const recShops = shopIds
            .map((sid) => db.shops.find((s) => s.id === sid))
            .filter(Boolean)
            .map((s) => ({
              shop_id: s.id,
              shop_name: s.name,
              shop_address: s.address,
              distance_m: Math.round(haversineM(body.latitude, body.longitude, s.latitude, s.longitude) * 10) / 10,
              shop_status: "open",
            }));
          const primary = recShops[0];
          const spoken = `Hello ${me.name.split(" ")[0]}! You are now in ${st.street_name}. This street is famous for ${st.famous_for}. Famous items here include ${formatItems(st.recommended_items.map((i) => i.name))}. You can buy them from ${formatItems(recShops.map((r) => r.shop_name))}.`;
          const discId = `sdisc-${Math.random().toString(16).slice(2, 10)}`;
          db.street_alerts.unshift({ id: discId, street_id: st.id, trigger_time: nowDt.toISOString() });
          streetDiscoveries.push({
            discovery_id: discId,
            street_id: st.id,
            street_name: st.street_name,
            famous_for: st.famous_for,
            description: st.description,
            shop_id: primary.shop_id,
            shop_name: primary.shop_name,
            shop_address: primary.shop_address,
            shop_status: "open",
            recommended_shops: recShops,
            distance_to_street_m: Math.round(distSt * 10) / 10,
            distance_to_shop_m: primary.distance_m,
            recommended_items: st.recommended_items,
            spoken_message: spoken,
            created_at: nowDt.toISOString(),
          });
        }
        streetDiscoveries.sort((a, b) => a.distance_to_street_m - b.distance_to_street_m);
        saveDb(db);
        return {
          tracking_enabled: true,
          active_route_id: route ? route.id : null,
          route_deviation_m: devM,
          is_off_route: isOffRoute,
          off_route_streak: streak,
          evaluated_tasks_count: pending.length,
          nearest_pending_shop_distance_m: nearest !== null ? Math.round(nearest * 10) / 10 : null,
          alerts,
          street_discoveries: streetDiscoveries,
        };
      }

      throw new Error(`Unsupported static route: ${method} ${cleanPath}`);
    },
  };
})();
