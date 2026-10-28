package com.zia.app.contracts

import com.google.gson.Gson
import com.zia.app.data.api.models.GroceryItemRequest
import com.zia.app.data.api.models.GrocerySessionResponse
import org.junit.Assert.*
import org.junit.Test

class GroceryContractTest {
    private val gson = Gson()

    @Test
    fun backendSessionDecodesArrayAndPreservesFractionalAndUnknownAmounts() {
        val resource = requireNotNull(javaClass.getResource("/grocery_session_contract.json"))
        val session = gson.fromJson(resource.readText(), GrocerySessionResponse::class.java)
        val items = requireNotNull(session.items)
        assertEquals(20, session.id)
        assertEquals("in_progress", session.status)
        assertEquals(3, items.size)
        assertEquals(0.75, requireNotNull(items[0].quantity), 0.00001)
        assertEquals(1.5, requireNotNull(items[1].quantity), 0.00001)
        assertNull(items[2].quantity)
        assertEquals("cup", items[0].unit)
        assertFalse(items[0].checked)
    }

    @Test
    fun measuredRequestAmountsEncodeAsJsonNumbers() {
        val item = GroceryItemRequest("rice", "pantry", 0.75, "cup")
        val json = gson.toJsonTree(item).asJsonObject
        assertTrue(json.getAsJsonPrimitive("quantity").isNumber)
        assertEquals(0.75, json["quantity"].asDouble, 0.00001)
    }
}
