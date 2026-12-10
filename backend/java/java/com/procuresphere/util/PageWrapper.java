package com.procuresphere.util;

import org.springframework.data.domain.Page;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

public class PageWrapper<T> implements Iterable<T> {

    private final Page<T> page;

    public PageWrapper(Page<T> page) {
        this.page = page;
    }

    public List<T> getItems() {
        return page.getContent();
    }

    @Override
    public Iterator<T> iterator() {
        return page.iterator();
    }

    public int getPage() {
        return page.getNumber() + 1;
    }

    public int getTotalPages() {
        return page.getTotalPages();
    }

    public long getTotal() {
        return page.getTotalElements();
    }

    public boolean getHas_prev() {
        return page.hasPrevious();
    }

    public int getPrev_num() {
        return Math.max(1, page.getNumber());
    }

    public boolean getHas_next() {
        return page.hasNext();
    }

    public int getNext_num() {
        return page.getNumber() + 2;
    }

    public List<Integer> getPages() {
        List<Integer> list = new ArrayList<>();
        int total = page.getTotalPages();
        for (int i = 1; i <= Math.max(1, total); i++) {
            list.add(i);
        }
        return list;
    }
}
